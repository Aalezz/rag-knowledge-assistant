"""BM25 over an inverted index."""
import math
import threading
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable

from app.core.text.arabic import tokenize


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75, tokenizer: Callable[[str], list[str]] = tokenize):
        self.k1, self.b, self.tokenizer = k1, b, tokenizer
        self._postings: dict[str, dict[str, int]] = defaultdict(dict)
        self._lengths: dict[str, int] = {}
        self._total_length = 0
        self._lock = threading.Lock()  # uploads and searches run in different threads

    def __len__(self) -> int:
        return len(self._lengths)

    def add(self, items: Iterable[tuple[str, str]]) -> None:
        counted = [(chunk_id, Counter(self.tokenizer(text))) for chunk_id, text in items]
        with self._lock:
            for chunk_id, counts in counted:
                if chunk_id in self._lengths:
                    continue
                self._lengths[chunk_id] = counts.total()
                self._total_length += counts.total()
                for term, tf in counts.items():
                    self._postings[term][chunk_id] = tf

    def remove(self, chunk_ids: Iterable[str]) -> None:
        with self._lock:
            gone = {c for c in chunk_ids if c in self._lengths}
            for chunk_id in gone:
                self._total_length -= self._lengths.pop(chunk_id)
            for term in list(self._postings):
                postings = self._postings[term]
                for chunk_id in gone & postings.keys():
                    del postings[chunk_id]
                if not postings:
                    del self._postings[term]

    def search(self, query: str, k: int = 10) -> list[tuple[str, float]]:
        terms = set(self.tokenizer(query))
        scores: dict[str, float] = defaultdict(float)
        with self._lock:
            n = len(self._lengths)
            if not n:
                return []
            average = self._total_length / n or 1.0
            for term in terms:
                postings = self._postings.get(term)
                if not postings:
                    continue
                idf = math.log(1 + (n - len(postings) + 0.5) / (len(postings) + 0.5))
                for chunk_id, tf in postings.items():
                    norm = self.k1 * (1 - self.b + self.b * self._lengths[chunk_id] / average)
                    scores[chunk_id] += idf * tf * (self.k1 + 1) / (tf + norm)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:k]
