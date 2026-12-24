"""Combine lexical and dense search with reciprocal rank fusion."""
from typing import Protocol

from app.core.retrieval.bm25 import BM25Index
from app.core.retrieval.store import Chunk, ChunkStore


class DenseIndex(Protocol):
    def add(self, chunks: list[Chunk]) -> None: ...
    def remove(self, chunk_ids: list[str]) -> None: ...
    def search(self, query: str, k: int) -> list[str]: ...


def reciprocal_rank_fusion(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


class HybridRetriever:
    def __init__(self, store: ChunkStore, dense: DenseIndex | None = None, candidates: int = 50):
        self.store, self.dense, self.candidates = store, dense, candidates
        self.bm25 = BM25Index()
        self.bm25.add((c.id, c.text) for c in store.all())

    def add(self, chunks: list[Chunk]) -> None:
        # Dense first: if embedding fails, nothing is recorded and the upload can be retried.
        if self.dense:
            self.dense.add(chunks)
        self.store.add(chunks)
        self.bm25.add((c.id, c.text) for c in chunks)

    def remove_document(self, document_id: str) -> int:
        ids = self.store.remove_document(document_id)
        self.bm25.remove(ids)
        if self.dense and ids:
            self.dense.remove(ids)
        return len(ids)

    def search(self, query: str, k: int) -> list[Chunk]:
        rankings = [[i for i, _ in self.bm25.search(query, self.candidates)]]
        if self.dense:
            rankings.append(self.dense.search(query, self.candidates))
        return self.store.get([i for i, _ in reciprocal_rank_fusion(rankings)[:k]])
