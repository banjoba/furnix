from __future__ import annotations
import asyncio
import json
from collections import defaultdict
from collections.abc import Callable, Coroutine
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, TypeVar
from uuid import uuid4

import redis.asyncio as aioredis

from app.core.config import get_settings

settings = get_settings()

Handler = Callable[["DomainEvent"], Coroutine[Any, Any, None]]
E = TypeVar("E", bound="DomainEvent")


@dataclass(frozen=True)
class DomainEvent:
    event_id: str = field(default_factory=lambda: str(uuid4()))
    occurred_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def event_type(self) -> str:
        return type(self).__name__


@dataclass(frozen=True)
class SceneUpdated(DomainEvent):
    scene_id: str = ""
    tenant_id: str = ""
    changed_by: str = ""


@dataclass(frozen=True)
class RenderRequested(DomainEvent):
    job_id: str = ""
    scene_id: str = ""
    tenant_id: str = ""


@dataclass(frozen=True)
class RenderCompleted(DomainEvent):
    job_id: str = ""
    result_url: str = ""
    duration_ms: int = 0


@dataclass(frozen=True)
class AnalysisCompleted(DomainEvent):
    job_id: str = ""
    tenant_id: str = ""
    objects_found: int = 0


class EventBus:
    def __init__(self) -> None:
        self._local: defaultdict[str, list[Handler]] = defaultdict(list)
        self._redis: aioredis.Redis | None = None

    def subscribe(self, event_type: type[E], handler: Handler) -> None:
        self._local[event_type.__name__].append(handler)

    async def publish(self, event: DomainEvent) -> None:
        for handler in self._local.get(event.event_type, []):
            asyncio.create_task(handler(event))

        if self._redis:
            await self._redis.publish(
                settings.redis_events_channel,
                json.dumps({"type": event.event_type, "payload": event.__dict__}),
            )

    async def connect_redis(self) -> None:
        self._redis = aioredis.from_url(settings.redis_url, decode_responses=True)

    async def close(self) -> None:
        if self._redis:
            await self._redis.aclose()


bus = EventBus()
