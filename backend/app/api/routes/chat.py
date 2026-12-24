import json
import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.models.schemas import ChatResponse, QueryRequest

router = APIRouter()
log = logging.getLogger("rag")
FAILURE = "The answer could not be generated. Try again in a moment."


@router.post("/chat", response_model=ChatResponse)
async def chat(body: QueryRequest, request: Request):
    result = None
    try:
        async for event in request.app.state.pipeline.answer(body.question, body.session_id):
            if event.get("done"):
                result = event
    except Exception as error:
        log.exception("chat failed")
        raise HTTPException(502, FAILURE) from error
    return result


@router.post("/chat/stream")
async def stream_chat(body: QueryRequest, request: Request):
    """Server-sent events: one per token as Claude writes it, then a final event with the sources."""

    async def events():
        try:
            async for event in request.app.state.pipeline.answer(body.question, body.session_id):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception:
            log.exception("stream failed")
            yield f"data: {json.dumps({'error': FAILURE})}\n\n"

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.delete("/chat/{session_id}")
async def clear_session(session_id: str, request: Request):
    await request.app.state.pipeline.memory.clear(session_id)
    return {"status": "cleared"}
