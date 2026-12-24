"""SQLite store for chunks. It is the source of truth; search indexes are rebuilt from it."""
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str
    document_id: str
    source: str
    page: int
    position: int
    text: str
    article: str = ""


class ChunkStore:
    def __init__(self, path: str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id TEXT PRIMARY KEY, document_id TEXT NOT NULL, source TEXT NOT NULL,
                page INTEGER NOT NULL, position INTEGER NOT NULL, text TEXT NOT NULL, article TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS chunks_document ON chunks(document_id);
            CREATE TABLE IF NOT EXISTS revision (value INTEGER NOT NULL);
            INSERT INTO revision SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM revision);
            """
        )

    def add(self, chunks: list[Chunk]) -> None:
        rows = [(c.id, c.document_id, c.source, c.page, c.position, c.text, c.article) for c in chunks]
        with self._lock, self._db:
            self._db.executemany("INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?)", rows)
            self._db.execute("UPDATE revision SET value = value + 1")

    def get(self, ids: list[str]) -> list[Chunk]:
        if not ids:
            return []
        marks = ",".join("?" * len(ids))
        with self._lock:
            rows = self._db.execute(f"SELECT * FROM chunks WHERE id IN ({marks})", ids).fetchall()
        found = {row[0]: Chunk(*row) for row in rows}
        return [found[i] for i in ids if i in found]

    def all(self) -> list[Chunk]:
        with self._lock:
            return [Chunk(*row) for row in self._db.execute("SELECT * FROM chunks").fetchall()]

    def has_document(self, document_id: str) -> int:
        with self._lock:
            return self._db.execute("SELECT COUNT(*) FROM chunks WHERE document_id = ?", (document_id,)).fetchone()[0]

    def documents(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT document_id, source, COUNT(*) FROM chunks GROUP BY document_id, source ORDER BY source"
            ).fetchall()
        return [{"document_id": d, "source": s, "chunks": n} for d, s, n in rows]

    def remove_document(self, document_id: str) -> list[str]:
        with self._lock, self._db:
            ids = [r[0] for r in self._db.execute("SELECT id FROM chunks WHERE document_id = ?", (document_id,))]
            self._db.execute("DELETE FROM chunks WHERE document_id = ?", (document_id,))
            self._db.execute("UPDATE revision SET value = value + 1")
        return ids

    @property
    def revision(self) -> int:
        """Changes whenever the indexed documents change; used to invalidate cached answers."""
        with self._lock:
            return self._db.execute("SELECT value FROM revision").fetchone()[0]
