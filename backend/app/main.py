import secrets
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from redis.asyncio import Redis

from app.api.routes import chat, ingest
from app.config import Settings
from app.core.generation.llm import ClaudeLLM
from app.core.generation.rag import RAGPipeline
from app.core.ingestion.chunker import DocumentChunker
from app.core.memory.conversation import ConversationMemory
from app.core.retrieval.hybrid import HybridRetriever
from app.core.retrieval.store import ChunkStore
from app.utils.cache import AnswerCache
from app.utils.metrics import configure_logging


async def require_api_key(request: Request, x_api_key: str = Header(default="")) -> None:
    expected = request.app.state.settings.app_api_key
    if expected and not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Missing or wrong X-API-Key.")


def create_app(settings: Settings | None = None, llm=None, dense=None) -> FastAPI:
    """`llm` and `dense` can be replaced in tests; by default they come from the settings."""
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        configure_logging()
        redis = Redis.from_url(settings.redis_url, decode_responses=True)
        index = dense
        if index is None and settings.embedding_model:
            from app.core.retrieval.dense import ChromaIndex, Embedder

            index = ChromaIndex(str(Path(settings.data_dir) / "chroma"), Embedder(settings.embedding_model))
        store = ChunkStore(str(Path(settings.data_dir) / "chunks.db"))
        app.state.settings = settings
        app.state.redis = redis
        app.state.ingest_lock = threading.Lock()
        app.state.chunker = DocumentChunker(settings.chunk_size, settings.chunk_overlap)
        app.state.retriever = HybridRetriever(store, index)
        app.state.pipeline = RAGPipeline(
            app.state.retriever,
            ConversationMemory(redis, settings.session_ttl_seconds, settings.history_turns),
            AnswerCache(redis, settings.cache_ttl_seconds),
            llm or ClaudeLLM(
                settings.anthropic_api_key, settings.llm_model, settings.max_output_tokens, settings.anthropic_base_url
            ),
            settings.top_k,
        )
        yield
        await redis.aclose()

    app = FastAPI(title="AI Knowledge Assistant", version="2.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-API-Key"],
    )
    protected = [Depends(require_api_key)]
    app.include_router(ingest.router, prefix="/api/v1", tags=["Documents"], dependencies=protected)
    app.include_router(chat.router, prefix="/api/v1", tags=["Chat"], dependencies=protected)

    @app.get("/health")
    async def health():
        try:
            await app.state.redis.ping()
        except Exception:
            return JSONResponse({"status": "redis unavailable"}, status_code=503)
        return {
            "status": "ok",
            "model": settings.llm_model,
            "search": "hybrid" if app.state.retriever.dense else "lexical",
            "chunks": len(app.state.retriever.bm25),
        }

    @app.get("/metrics", include_in_schema=False)
    async def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app
