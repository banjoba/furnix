from fastapi import APIRouter, status

from app.core.config import get_settings
from app.core.exceptions import payload_too_large, unprocessable
from app.core.events import AnalysisCompleted, bus
from app.core.security import CurrentUser
from app.domains.analysis.models import AnalysisRequest, AnalysisResult
from app.domains.analysis.pipeline import VisionPipeline, VisionPipelineStub

settings = get_settings()
router = APIRouter(prefix="/analysis", tags=["Analysis"])


def _pipeline() -> VisionPipeline:
    return VisionPipelineStub() if settings.stub_ai else VisionPipeline()


@router.post(
    "/",
    response_model=AnalysisResult,
    summary="Analyze furniture in a room photo",
    description=(
        "Accepts an image URL or base64-encoded JPEG/PNG. "
        "Returns every detected furniture piece with category, style, materials, colors, and bounding box. "
        "Also returns overall room context (type, lighting, dominant style, color palette)."
    ),
)
async def analyze(
    body: AnalysisRequest,
    user: CurrentUser,
    pipeline: VisionPipeline = ...,  # overridden by FastAPI DI via dependency
) -> AnalysisResult:
    if not body.image_url and not body.image_base64:
        raise unprocessable("Provide either image_url or image_base64", "MISSING_IMAGE")

    if body.image_base64:
        size_mb = len(body.image_base64) * 3 / 4 / 1_048_576
        if size_mb > settings.max_image_mb:
            raise payload_too_large(settings.max_image_mb)

    result = await _pipeline().run(
        image_url=body.image_url,
        image_base64=body.image_base64,
        detect_dimensions=body.detect_dimensions,
    )

    await bus.publish(
        AnalysisCompleted(
            job_id=result.job_id,
            tenant_id=user.tenant_id,
            objects_found=len(result.objects),
        )
    )

    return result
