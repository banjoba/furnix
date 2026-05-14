from __future__ import annotations
from enum import StrEnum
from typing import Annotated
from pydantic import BaseModel, Field


class RenderQuality(StrEnum):
    DRAFT = "draft"
    STANDARD = "standard"
    HIGH = "high"
    ULTRA = "ultra"


class RenderFormat(StrEnum):
    WEBP = "webp"
    JPEG = "jpeg"
    PNG = "png"
    EXR = "exr"


class RenderStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class RenderRequest(BaseModel):
    scene_id: str
    quality: RenderQuality = RenderQuality.HIGH
    width: Annotated[int, Field(ge=256, le=8192)] = 1920
    height: Annotated[int, Field(ge=256, le=8192)] = 1080
    format: RenderFormat = RenderFormat.WEBP
    transparent_background: bool = False
    include_wireframe: bool = False


class RenderJob(BaseModel):
    id: str
    scene_id: str
    tenant_id: str
    request: RenderRequest
    status: RenderStatus = RenderStatus.QUEUED
    progress: Annotated[int, Field(ge=0, le=100)] = 0
    result_url: str | None = None
    error: str | None = None
    queued_at: str
    started_at: str | None = None
    completed_at: str | None = None
    estimated_seconds: int


_QUALITY_SECONDS = {
    RenderQuality.DRAFT: 5,
    RenderQuality.STANDARD: 18,
    RenderQuality.HIGH: 45,
    RenderQuality.ULTRA: 120,
}


def estimate_render_seconds(req: RenderRequest) -> int:
    base = _QUALITY_SECONDS[req.quality]
    mp = (req.width * req.height) / 2_073_600
    return max(int(base * mp), 3)
