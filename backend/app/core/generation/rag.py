"""Question answering: memory, retrieval, grounded generation and citation checks."""
import asyncio
import logging
import re
import time
from collections.abc import AsyncIterator

from app.core.generation.llm import Usage
from app.core.generation.prompts import CONDENSE, SYSTEM, with_sources
from app.core.memory.conversation import ConversationMemory
from app.core.retrieval.hybrid import HybridRetriever
from app.utils import metrics
from app.utils.cache import AnswerCache

log = logging.getLogger("rag")
_CITATION = re.compile(r"\[(\d+)\]")
_ARABIC = re.compile(r"[\u0621-\u064A]")

NO_MATCH = {
    "ar": "لم أجد في المستندات المرفوعة ما يجيب عن هذا السؤال.",
    "en": "I could not find anything in the uploaded documents that answers this question.",
}


class RAGPipeline:
    def __init__(self, retriever: HybridRetriever, memory: ConversationMemory, cache: AnswerCache, llm, top_k: int):
        self.retriever, self.memory, self.cache, self.llm, self.top_k = retriever, memory, cache, llm, top_k

    async def answer(self, question: str, session_id: str) -> AsyncIterator[dict]:
        """Yield {"token": str} events, then one {"done": True, ...} event."""
        started = time.perf_counter()
        history = await self.memory.get(session_id)

        # An answer that depended on earlier turns must not be reused in another conversation.
        cache_key = None
        if not history:
            cache_key = self.cache.key(question, self.llm.model, self.retriever.store.revision)
            cached = await self.cache.get(cache_key)
            if cached:
                metrics.ANSWERS.labels("cached").inc()
                yield {"token": cached["answer"]}
                await self.memory.append(session_id, question, cached["answer"])
                yield {**cached, "done": True, "cached": True}
                return

        usage = Usage()
        query = question
        if history:
            messages = [*history, {"role": "user", "content": question}]
            query = await self.llm.complete(CONDENSE, messages, usage) or question

        with metrics.RETRIEVAL_SECONDS.time():
            chunks = await asyncio.to_thread(self.retriever.search, query, self.top_k)

        parts: list[str] = []
        if not chunks:
            parts.append(NO_MATCH["ar" if _ARABIC.search(question) else "en"])
            yield {"token": parts[0]}
        else:
            messages = [*history, {"role": "user", "content": with_sources(question, chunks)}]
            async for token in self.llm.stream(SYSTEM, messages, usage):
                if not parts:
                    metrics.FIRST_TOKEN_SECONDS.observe(time.perf_counter() - started)
                parts.append(token)
                yield {"token": token}

        answer = "".join(parts)
        cited = sorted({int(n) for n in _CITATION.findall(answer)})
        result = {
            "answer": answer,
            "sources": [
                {"number": n, "source": c.source, "page": c.page, "article": c.article, "content": c.text}
                for n, c in enumerate(chunks, start=1)
                if n in cited
            ],
            # Numbers the model cited that match no source: a sign of an invented citation.
            "invalid_citations": [n for n in cited if not 1 <= n <= len(chunks)],
            "usage": {"input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens},
        }
        await self.memory.append(session_id, question, answer)
        if cache_key and chunks:
            await self.cache.set(cache_key, result)

        metrics.ANSWERS.labels("answered" if chunks else "no_match").inc()
        metrics.TOKENS.labels("input").inc(usage.input_tokens)
        metrics.TOKENS.labels("output").inc(usage.output_tokens)
        if result["invalid_citations"]:
            metrics.INVALID_CITATIONS.inc()
        seconds = round(time.perf_counter() - started, 3)
        fields = {"session": session_id, "retrieved": len(chunks), "cited": cited, "seconds": seconds}
        log.info("answered", extra={"fields": {**fields, **result["usage"]}})
        yield {**result, "done": True, "cached": False}
