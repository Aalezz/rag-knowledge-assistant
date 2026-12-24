"""Extract text from uploaded documents, one entry per page."""
from pathlib import Path

import docx
from pypdf import PdfReader

SUPPORTED = {".pdf", ".docx", ".txt"}


class UnreadableDocument(ValueError):
    """The file type is unsupported, damaged or contains no text."""


def load_pages(path: str) -> list[tuple[int, str]]:
    suffix = Path(path).suffix.lower()
    if suffix not in SUPPORTED:
        raise UnreadableDocument(f"Unsupported file type '{suffix}'. Use PDF, DOCX or TXT.")
    try:
        if suffix == ".pdf":
            pages = [(i, page.extract_text() or "") for i, page in enumerate(PdfReader(path).pages, start=1)]
        elif suffix == ".docx":
            document = docx.Document(path)
            lines = [p.text for p in document.paragraphs]
            for table in document.tables:
                lines += [" | ".join(cell.text for cell in row.cells) for row in table.rows]
            pages = [(1, "\n".join(lines))]
        else:
            pages = [(1, Path(path).read_text(encoding="utf-8-sig"))]
    except Exception as error:
        raise UnreadableDocument("The file could not be read. It may be damaged or password-protected.") from error
    pages = [(number, text) for number, text in pages if text.strip()]
    if not pages:
        raise UnreadableDocument("No text found. Scanned documents need OCR before upload.")
    return pages
