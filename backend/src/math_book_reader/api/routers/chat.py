import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from math_book_reader.api.deps import get_container
from math_book_reader.api.schemas import ChatRequest
from math_book_reader.container import Container

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/sessions")
async def sessions(c: Container = Depends(get_container)) -> list[dict]:
    return await c.chats.sessions()


@router.get("/sessions/{session_id}/messages")
async def messages(session_id: str, c: Container = Depends(get_container)) -> list[dict]:
    return await c.chats.messages(session_id)


@router.delete("/sessions/{session_id}", status_code=204)
async def delete_session(session_id: str, c: Container = Depends(get_container)) -> None:
    await c.chats.delete(session_id)


@router.post("/stream")
async def stream(body: ChatRequest, c: Container = Depends(get_container)) -> StreamingResponse:
    async def events():
        async for event in c.chat.stream(body.session_id, body.text):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
