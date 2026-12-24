"""Exact dense search, used only by the evaluation."""
import numpy as np

from app.core.retrieval.dense import Embedder


class DenseSearch:
    def __init__(self, model: str, corpus: dict[str, str], queries: list[str]):
        embedder = Embedder(model)
        self.ids = list(corpus)
        self.matrix = np.asarray(embedder.passages(list(corpus.values())))
        self.queries = dict(zip(queries, np.asarray(embedder.queries(queries)), strict=True))

    def search(self, query: str, k: int) -> list[str]:
        scores = self.matrix @ self.queries[query]
        top = np.argpartition(-scores, k)[:k]
        return [self.ids[i] for i in top[np.argsort(-scores[top])]]
