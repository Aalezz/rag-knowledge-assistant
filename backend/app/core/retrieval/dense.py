"""Dense search with a multilingual sentence-transformers model and ChromaDB."""
from app.core.retrieval.store import Chunk


class Embedder:
    """E5 models expect "query: " and "passage: " prefixes; other models do not."""

    def __init__(self, model: str):
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model)
        self._e5 = "e5" in model.lower()

    def _encode(self, texts: list[str], prefix: str) -> list[list[float]]:
        texts = [prefix + t for t in texts] if self._e5 else texts
        return self._model.encode(texts, normalize_embeddings=True, batch_size=64).tolist()

    def passages(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts, "passage: ")

    def queries(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts, "query: ")


class ChromaIndex:
    def __init__(self, path: str, embedder, name: str = "chunks"):
        import chromadb
        from chromadb.config import Settings

        client = chromadb.PersistentClient(path, settings=Settings(anonymized_telemetry=False))
        self._collection = client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
        self._embedder = embedder

    def add(self, chunks: list[Chunk]) -> None:
        for start in range(0, len(chunks), 256):
            batch = chunks[start : start + 256]
            self._collection.upsert(
                ids=[c.id for c in batch], embeddings=self._embedder.passages([c.text for c in batch])
            )

    def remove(self, chunk_ids: list[str]) -> None:
        self._collection.delete(ids=chunk_ids)

    def search(self, query: str, k: int) -> list[str]:
        count = self._collection.count()
        if not count:
            return []
        found = self._collection.query(query_embeddings=self._embedder.queries([query]), n_results=min(k, count))
        return found["ids"][0]
