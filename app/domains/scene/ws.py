from __future__ import annotations
import asyncio
import json
from collections import defaultdict
from typing import Any

from fastapi import WebSocket, WebSocketDisconnect

from app.domains.scene.models import WsMessage, WsMessageType


class SessionRegistry:
    """Manages active WebSocket connections per scene."""

    def __init__(self) -> None:
        self._sessions: defaultdict[str, dict[str, WebSocket]] = defaultdict(dict)

    async def join(self, scene_id: str, user_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._sessions[scene_id][user_id] = ws
        await self._broadcast(
            scene_id,
            WsMessage(type=WsMessageType.PRESENCE, user_id=user_id, payload={"event": "joined", "online": list(self._sessions[scene_id].keys())}),
            exclude=None,
        )

    async def leave(self, scene_id: str, user_id: str) -> None:
        self._sessions[scene_id].pop(user_id, None)
        if not self._sessions[scene_id]:
            del self._sessions[scene_id]
            return
        await self._broadcast(
            scene_id,
            WsMessage(type=WsMessageType.PRESENCE, user_id=user_id, payload={"event": "left", "online": list(self._sessions[scene_id].keys())}),
            exclude=user_id,
        )

    async def relay(self, scene_id: str, sender_id: str, raw: str) -> None:
        try:
            msg = WsMessage.model_validate_json(raw)
        except Exception:
            return

        if msg.type in (WsMessageType.ITEM_MOVED, WsMessageType.ITEM_ADDED, WsMessageType.ITEM_REMOVED, WsMessageType.CAMERA_CHANGED):
            await self._broadcast(scene_id, msg, exclude=sender_id)
        elif msg.type == WsMessageType.CURSOR:
            await self._broadcast(scene_id, msg, exclude=sender_id)

    async def _broadcast(self, scene_id: str, msg: WsMessage, exclude: str | None) -> None:
        payload = msg.model_dump_json()
        dead: list[str] = []

        for uid, ws in self._sessions[scene_id].items():
            if uid == exclude:
                continue
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(uid)

        for uid in dead:
            self._sessions[scene_id].pop(uid, None)

    def active_users(self, scene_id: str) -> list[str]:
        return list(self._sessions.get(scene_id, {}).keys())


registry = SessionRegistry()


async def scene_ws_handler(ws: WebSocket, scene_id: str, user_id: str) -> None:
    await registry.join(scene_id, user_id, ws)
    try:
        while True:
            raw = await ws.receive_text()
            await registry.relay(scene_id, user_id, raw)
    except WebSocketDisconnect:
        await registry.leave(scene_id, user_id)
