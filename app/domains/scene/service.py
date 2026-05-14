from __future__ import annotations
import uuid
from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.events import SceneUpdated, bus
from app.core.exceptions import not_found, forbidden, unprocessable
from app.domains.scene.models import (
    SceneCamera,
    SceneCreateRequest,
    SceneLight,
    SceneLightType,
    SceneResponse,
    SceneUpdateRequest,
    LightType,
)

settings = get_settings()

_DEFAULT_LIGHTS: list[SceneLight] = [
    SceneLight(id="light-ambient", type=LightType.AMBIENT, intensity=0.35, color="#FFFFFF", position=(0, 5, 0), cast_shadows=False),
    SceneLight(id="light-key", type=LightType.DIRECTIONAL, intensity=0.85, color="#FFF5E0", position=(4, 9, 5), cast_shadows=True),
    SceneLight(id="light-fill", type=LightType.DIRECTIONAL, intensity=0.22, color="#D6E8FF", position=(-5, 3, -3), cast_shadows=False),
]


class SceneService:
    async def create(self, tenant_id: str, user_id: str, req: SceneCreateRequest) -> SceneResponse:
        self._check_capacity(req.items)
        now = datetime.now(timezone.utc).isoformat()
        return SceneResponse(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            name=req.name,
            room_type=req.room_type,
            dimensions=req.dimensions,
            items=req.items,
            lights=req.lights or _DEFAULT_LIGHTS,
            camera=req.camera,
            thumbnail_url=None,
            created_at=now,
            updated_at=now,
            created_by=user_id,
        )

    async def get(self, tenant_id: str, scene_id: str) -> SceneResponse:
        scene = await self._load(scene_id)
        if scene.tenant_id != tenant_id:
            raise forbidden()
        return scene

    async def update(self, tenant_id: str, user_id: str, scene_id: str, req: SceneUpdateRequest) -> SceneResponse:
        scene = await self.get(tenant_id, scene_id)

        if req.items is not None:
            self._check_capacity(req.items)
            scene = scene.model_copy(update={"items": req.items})

        if req.name is not None:
            scene = scene.model_copy(update={"name": req.name})
        if req.lights is not None:
            scene = scene.model_copy(update={"lights": req.lights})
        if req.camera is not None:
            scene = scene.model_copy(update={"camera": req.camera})

        scene = scene.model_copy(update={"updated_at": datetime.now(timezone.utc).isoformat()})

        await bus.publish(SceneUpdated(scene_id=scene_id, tenant_id=tenant_id, changed_by=user_id))

        return scene

    def _check_capacity(self, items: list) -> None:
        if len(items) > settings.scene_max_items:
            raise unprocessable(
                f"Scene cannot hold more than {settings.scene_max_items} items",
                "SCENE_CAPACITY_EXCEEDED",
            )

    async def _load(self, scene_id: str) -> SceneResponse:
        # TODO: replace with DB repository call
        raise not_found("scene", scene_id)
