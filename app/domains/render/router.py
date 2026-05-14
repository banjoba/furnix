from fastapi import APIRouter, Depends, status

from app.core.security import CurrentUser
from app.domains.render.models import RenderJob, RenderRequest
from app.domains.render.service import RenderService

router = APIRouter(prefix="/renders", tags=["Renders"])


def _service() -> RenderService:
    return RenderService()


@router.post(
    "/",
    response_model=RenderJob,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit a photorealistic render job",
    description=(
        "Enqueues a render for the given scene. "
        "Poll `GET /renders/{job_id}` until `status == completed`, then download `result_url`."
    ),
)
async def submit_render(
    body: RenderRequest,
    user: CurrentUser,
    service: RenderService = Depends(_service),
) -> RenderJob:
    return await service.submit(user.tenant_id, body)


@router.get("/{job_id}", response_model=RenderJob, summary="Poll render job status")
async def get_render(
    job_id: str,
    user: CurrentUser,
    service: RenderService = Depends(_service),
) -> RenderJob:
    return await service.get_job(user.tenant_id, job_id)
