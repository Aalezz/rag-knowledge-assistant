import asyncio
import hashlib
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from app.core.ingestion.loader import SUPPORTED, UnreadableDocument, load_pages
from app.models.schemas import IngestResponse

router = APIRouter()


def _index(state, data: bytes, filename: str, suffix: str) -> IngestResponse:
    document_id = hashlib.sha256(data).hexdigest()[:24]
    with state.ingest_lock:
        existing = state.retriever.store.has_document(document_id)
        if existing:
            return IngestResponse(
                document_id=document_id, filename=filename, chunks_indexed=existing, already_indexed=True
            )
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(data)
        try:
            chunks = state.chunker.chunk(load_pages(tmp.name), filename, document_id)
        finally:
            os.unlink(tmp.name)
        state.retriever.add(chunks)
    return IngestResponse(document_id=document_id, filename=filename, chunks_indexed=len(chunks))


@router.post("/ingest", response_model=IngestResponse)
async def ingest(request: Request, file: UploadFile = File(...)):
    state = request.app.state
    filename = Path(file.filename or "document").name
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(415, f"Unsupported file type '{suffix}'. Use PDF, DOCX or TXT.")
    limit = state.settings.max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"The file is larger than {state.settings.max_upload_mb} MB.")
    try:
        return await asyncio.to_thread(_index, state, data, filename, suffix)
    except UnreadableDocument as error:
        raise HTTPException(422, str(error)) from error


@router.get("/documents")
async def documents(request: Request) -> list[dict]:
    return request.app.state.retriever.store.documents()


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, request: Request) -> dict:
    state = request.app.state

    def remove() -> int:
        with state.ingest_lock:
            return state.retriever.remove_document(document_id)

    removed = await asyncio.to_thread(remove)
    if not removed:
        raise HTTPException(404, "Document not found.")
    return {"document_id": document_id, "chunks_removed": removed}
