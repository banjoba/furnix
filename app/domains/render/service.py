from __future__ import annotations
import json
import uuid
from datetime import datetime, timezone

import redis.asyncio as aioredis

from app.core.config import get_settings
from app.core.events import RenderRequested, bus
from app.core.exceptions import not_found
from app.domains.render.models import RenderJob, RenderRequest, RenderStatus, estimate_render_seconds

settings = get_settings()


class RenderService:
    def __init__(self) -> None:
        self._redis = aioredis.from_url(settings.redis_url, decode_responses=True)

    async def submit(self, tenant_id: str, req: RenderRequest) -> RenderJob:
        job = RenderJob(
            id=str(uuid.uuid4()),
            scene_id=req.scene_id,
            tenant_id=tenant_id,
            request=req,
            status=RenderStatus.QUEUED,
            queued_at=datetime.now(timezone.utc).isoformat(),
            estimated_seconds=estimate_render_seconds(req),
        )

        await self._redis.set(f"render:job:{job.id}", job.model_dump_json(), ex=60 * 60 * 24)
        await self._redis.lpush(settings.redis_render_queue, job.model_dump_json())

        await bus.publish(RenderRequested(job_id=job.id, scene_id=req.scene_id, tenant_id=tenant_id))

        return job

    async def get_job(self, tenant_id: str, job_id: str) -> RenderJob:
        raw = await self._redis.get(f"render:job:{job_id}")
        if not raw:
            raise not_found("render_job", job_id)

        job = RenderJob.model_validate_json(raw)
        if job.tenant_id != tenant_id:
            raise not_found("render_job", job_id)

        return job

    async def close(self) -> None:
        await self._redis.aclose()
