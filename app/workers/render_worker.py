"""
Render worker — pulls jobs from the Redis queue and simulates rendering.
Run with: python -m app.workers.render_worker
In production, swap the stub renderer for a call to your rendering engine (e.g. Blender, Three.js server-side, or a cloud render API).
"""
from __future__ import annotations
import asyncio
import json
import time
from datetime import datetime, timezone

import redis.asyncio as aioredis

from app.core.config import get_settings
from app.core.events import RenderCompleted, bus
from app.domains.render.models import RenderJob, RenderStatus

settings = get_settings()


class RenderWorker:
    def __init__(self) -> None:
        self._redis = aioredis.from_url(settings.redis_url, decode_responses=True)

    async def run(self) -> None:
        print(f"[render-worker] listening on {settings.redis_render_queue}")
        await bus.connect_redis()

        while True:
            item = await self._redis.brpop(settings.redis_render_queue, timeout=5)
            if not item:
                continue

            _, raw = item
            job = RenderJob.model_validate_json(raw)
            await self._process(job)

    async def _process(self, job: RenderJob) -> None:
        started = time.monotonic()
        print(f"[render-worker] starting job={job.id} scene={job.scene_id} quality={job.request.quality}")

        await self._update_status(job.id, RenderStatus.PROCESSING, progress=0, started_at=datetime.now(timezone.utc).isoformat())

        steps = [20, 45, 70, 90, 100]
        pause = job.estimated_seconds / len(steps)

        for pct in steps:
            await asyncio.sleep(pause)
            await self._update_status(job.id, RenderStatus.PROCESSING, progress=pct)

        result_url = f"{settings.cdn_base_url}/renders/{job.id}.{job.request.format}"
        duration_ms = int((time.monotonic() - started) * 1000)

        await self._update_status(
            job.id,
            RenderStatus.COMPLETED,
            progress=100,
            result_url=result_url,
            completed_at=datetime.now(timezone.utc).isoformat(),
        )

        await bus.publish(RenderCompleted(job_id=job.id, result_url=result_url, duration_ms=duration_ms))
        print(f"[render-worker] completed job={job.id} in {duration_ms}ms → {result_url}")

    async def _update_status(self, job_id: str, status: RenderStatus, **kwargs) -> None:
        raw = await self._redis.get(f"render:job:{job_id}")
        if not raw:
            return
        data = json.loads(raw)
        data.update({"status": status.value, **kwargs})
        await self._redis.set(f"render:job:{job_id}", json.dumps(data), ex=60 * 60 * 24)


if __name__ == "__main__":
    asyncio.run(RenderWorker().run())
