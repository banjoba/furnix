from fastapi import APIRouter, Depends, WebSocket, status

from app.core.security import CurrentUser, get_principal
from app.domains.scene.models import SceneCreateRequest, SceneResponse, SceneUpdateRequest
from app.domains.scene.service import SceneService
from app.domains.scene.ws import scene_ws_handler

router = APIRouter(prefix="/scenes", tags=["Scenes"])


def _service() -> SceneService:
    return SceneService()


@router.post("/", response_model=SceneResponse, status_code=status.HTTP_201_CREATED)
async def create_scene(
    body: SceneCreateRequest,
    user: CurrentUser,
    service: SceneService = Depends(_service),
) -> SceneResponse:
    return await service.create(user.tenant_id, user.user_id, body)


@router.get("/{scene_id}", response_model=SceneResponse)
async def get_scene(
    scene_id: str,
    user: CurrentUser,
    service: SceneService = Depends(_service),
) -> SceneResponse:
    return await service.get(user.tenant_id, scene_id)


@router.patch("/{scene_id}", response_model=SceneResponse)
async def update_scene(
    scene_id: str,
    body: SceneUpdateRequest,
    user: CurrentUser,
    service: SceneService = Depends(_service),
) -> SceneResponse:
    return await service.update(user.tenant_id, user.user_id, scene_id, body)


@router.websocket("/{scene_id}/collaborate")
async def collaborate(
    ws: WebSocket,
    scene_id: str,
    token: str,
) -> None:
    principal = get_principal.__wrapped__(token)  # type: ignore[attr-defined]
    await scene_ws_handler(ws, scene_id, principal.user_id)
