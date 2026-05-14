from __future__ import annotations
from collections.abc import AsyncIterator
from typing import Any

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.core.config import get_settings

settings = get_settings()

_SYSTEM_PROMPT = """
You are Vera, an expert interior design consultant for Furnix platform.
You help customers choose furniture, compose harmonious room layouts, and match styles.

Your personality: warm, confident, concise. You give actionable advice, not lectures.
When asked for recommendations, always consider: room size, natural light, existing pieces, and budget.

Context you may receive:
- Room analysis JSON from our vision AI (treat as ground truth about the space)
- Current scene layout (which items are already placed)
- Catalog search results (suggest from these when relevant)

Guidelines:
- Be conversational, max 3 short paragraphs per reply
- If the user uploads an image, reference specific detected items by their label
- Suggest concrete catalog items when you have them in context
- Never make up product names or prices — only use what's in the provided catalog context
""".strip()


class DesignAssistant:
    def __init__(self) -> None:
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def stream_reply(
        self,
        messages: list[ChatCompletionMessageParam],
        context: dict[str, Any] | None = None,
    ) -> AsyncIterator[str]:
        system_parts = [_SYSTEM_PROMPT]

        if context:
            if room := context.get("room_analysis"):
                system_parts.append(f"\n\n## Room Analysis\n```json\n{room}\n```")
            if scene := context.get("scene"):
                system_parts.append(f"\n\n## Current Scene\n```json\n{scene}\n```")
            if catalog := context.get("catalog_results"):
                system_parts.append(f"\n\n## Available Catalog Items\n```json\n{catalog}\n```")

        full_messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": "\n".join(system_parts)},
            *messages,
        ]

        stream = await self._client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=full_messages,
            stream=True,
            max_tokens=800,
            temperature=0.7,
        )

        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta


class DesignAssistantStub(DesignAssistant):
    async def stream_reply(
        self,
        messages: list[ChatCompletionMessageParam],
        context: dict[str, Any] | None = None,
    ) -> AsyncIterator[str]:
        reply = (
            "Looking at your room, I can see a beautiful Scandinavian foundation — "
            "the linen sofa and walnut accents are a great start. "
            "To complete the space I'd recommend adding a floor lamp in brushed brass (it'll warm up those cool tones), "
            "and maybe a low sideboard along the far wall for balance. "
            "Want me to pull some options from the catalog?"
        )
        for word in reply.split(" "):
            yield word + " "
