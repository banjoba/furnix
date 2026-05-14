from __future__ import annotations
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.security import CurrentUser
from app.domains.assistant.service import DesignAssistant, DesignAssistantStub

settings = get_settings()
router = APIRouter(prefix="/assistant", tags=["Design Assistant"])


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]
    context: dict[str, Any] | None = None


def _assistant() -> DesignAssistant:
    return DesignAssistantStub() if settings.stub_ai else DesignAssistant()


@router.post(
    "/chat",
    summary="Chat with the AI design consultant",
    description=(
        "Streams a response from Vera, the AI interior design assistant. "
        "Pass optional `context` with `room_analysis`, `scene`, or `catalog_results` "
        "to give the assistant awareness of the current state."
    ),
    response_class=StreamingResponse,
)
async def chat(body: ChatRequest, user: CurrentUser) -> StreamingResponse:
    messages = [{"role": m.role, "content": m.content} for m in body.messages]
    assistant = _assistant()

    async def event_stream():
        async for chunk in assistant.stream_reply(messages, body.context):
            yield chunk

    return StreamingResponse(event_stream(), media_type="text/plain; charset=utf-8")
