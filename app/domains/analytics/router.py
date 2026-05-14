from typing import Annotated
from fastapi import APIRouter, Depends, Query

from app.core.exceptions import forbidden
from app.core.security import CurrentUser
from app.domains.analytics.service import AnalyticsService, ConversionReport, StyleTrend

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _service() -> AnalyticsService:
    return AnalyticsService()


@router.get("/trends", response_model=list[StyleTrend])
async def style_trends(
    user: CurrentUser,
    days: Annotated[int, Query(ge=7, le=365)] = 30,
    service: AnalyticsService = Depends(_service),
) -> list[StyleTrend]:
    return await service.style_trends(user.tenant_id, days)


@router.get("/conversions", response_model=ConversionReport)
async def conversion_report(
    user: CurrentUser,
    days: Annotated[int, Query(ge=7, le=365)] = 30,
    service: AnalyticsService = Depends(_service),
) -> ConversionReport:
    if not user.is_admin:
        raise forbidden("Only admins can view conversion reports")
    return await service.conversion_report(user.tenant_id, days)
