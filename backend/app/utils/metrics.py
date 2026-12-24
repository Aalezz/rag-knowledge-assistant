"""Prometheus metrics and JSON logs."""
import json
import logging

from prometheus_client import Counter, Histogram

ANSWERS = Counter("rag_answers_total", "Questions answered", ["outcome"])
TOKENS = Counter("rag_llm_tokens_total", "LLM tokens used", ["direction"])
INVALID_CITATIONS = Counter("rag_invalid_citation_answers_total", "Answers citing a source that does not exist")
RETRIEVAL_SECONDS = Histogram("rag_retrieval_seconds", "Time spent retrieving chunks")
FIRST_TOKEN_SECONDS = Histogram(
    "rag_first_token_seconds", "Time until the first answer token", buckets=(0.25, 0.5, 1, 2, 4, 8, 16)
)


class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
