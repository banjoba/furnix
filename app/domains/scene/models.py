from __future__ import annotations
from enum import StrEnum
from typing import Annotated
from pydantic import BaseModel, Field

from app.domains.analysis.models import RoomType


class RoomDimensions(BaseModel):
    width_cm: Annotated[float, Field(gt=0)]
    depth_cm: Annotated[float, Field(gt=0)]
    height_cm: Annotated[float, Field(gt=0, default=265.0)]


class Transform(BaseModel):
    position: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0)


class SceneItem(BaseModel):
    id: str
    catalog_item_id: str
    transform: Transform = Field(default_factory=Transform)
    color_variant_id: str | None = None
    label: str | None = None


class LightType(StrEnum):
    AMBIENT = "ambient"
    DIRECTIONAL = "directional"
    POINT = "point"
    SPOT = "spot"


class SceneLight(BaseModel):
    id: str
    type: LightType
    intensity: Annotated[float, Field(ge=0, le=10)] = 1.0
    color: str = "#FFFFFF"
    position: tuple[float, float, float] = (0.0, 5.0, 0.0)
    cast_shadows: bool = True


class CameraPreset(StrEnum):
    FRONT = "front"
    ISOMETRIC = "isometric"
    BIRDS_EYE = "birds_eye"
    CUSTOM = "custom"


class SceneCamera(BaseModel):
    preset: CameraPreset = CameraPreset.ISOMETRIC
    position: tuple[float, float, float] = (5.0, 4.0, 5.0)
    target: tuple[float, float, float] = (0.0, 0.0, 0.0)
    fov_deg: Annotated[float, Field(ge=20, le=120)] = 60.0


class SceneCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    room_type: RoomType
    dimensions: RoomDimensions
    items: list[SceneItem] = Field(default_factory=list)
    lights: list[SceneLight] = Field(default_factory=list)
    camera: SceneCamera = Field(default_factory=SceneCamera)


class SceneUpdateRequest(BaseModel):
    name: str | None = None
    items: list[SceneItem] | None = None
    lights: list[SceneLight] | None = None
    camera: SceneCamera | None = None


class SceneResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    room_type: RoomType
    dimensions: RoomDimensions
    items: list[SceneItem]
    lights: list[SceneLight]
    camera: SceneCamera
    thumbnail_url: str | None = None
    created_at: str
    updated_at: str
    created_by: str


# WebSocket messages
class WsMessageType(StrEnum):
    ITEM_MOVED = "item_moved"
    ITEM_ADDED = "item_added"
    ITEM_REMOVED = "item_removed"
    CAMERA_CHANGED = "camera_changed"
    CURSOR = "cursor"
    PRESENCE = "presence"


class WsMessage(BaseModel):
    type: WsMessageType
    user_id: str
    payload: dict
