"""Split documents into chunks, keeping the articles of Arabic regulations whole where possible."""
import hashlib
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.retrieval.store import Chunk

# A line that opens an article: "المادة الثانية والتسعون:", "مادة (12)", "Article 12".
_ARTICLE = re.compile(
    r"^[ \t]*((?:ال)?مادة[ \t]+(?:\(?[0-9٠-٩]+\)?|ال[^\n:.،]{2,60})|Article[ \t]+\(?\d+\)?)[ \t]*(?=[:.\-–\n]|$)",
    re.MULTILINE | re.IGNORECASE,
)


class DocumentChunker:
    def __init__(self, chunk_size: int, chunk_overlap: int):
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", "؛ ", "، ", " ", ""],
        )

    def chunk(self, pages: list[tuple[int, str]], source: str, document_id: str) -> list[Chunk]:
        chunks: list[Chunk] = []
        article = ""
        for page, text in pages:
            for heading, body in self._sections(text):
                article = heading or article  # an article can continue on the next page
                for piece in self._splitter.split_text(body):
                    position = len(chunks)
                    digest = hashlib.sha256(f"{document_id}:{position}".encode()).hexdigest()[:24]
                    chunks.append(Chunk(digest, document_id, source, page, position, piece, article))
        return chunks

    @staticmethod
    def _sections(text: str) -> list[tuple[str, str]]:
        starts = list(_ARTICLE.finditer(text))
        if not starts:
            return [("", text)]
        sections = [("", text[: starts[0].start()])] if text[: starts[0].start()].strip() else []
        ends = [m.start() for m in starts[1:]] + [len(text)]
        for match, end in zip(starts, ends, strict=True):
            sections.append((match.group(1).strip(), text[match.start() : end].strip()))
        return sections
