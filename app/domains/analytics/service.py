from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated

from pydantic import BaseModel, Field

from app.domains.catalog.models import StyleTag


class StyleTrend(BaseModel):
    style: StyleTag
    analyses_count: int
    week_over_week_delta: float = Field(description="Percentage change vs previous week")
    top_items: list[str] = Field(default_factory=list, description="Top catalog item IDs for this style")


class FunnelStep(BaseModel):
    step: str
    users: int
    drop_off_rate: float = Field(ge=0, le=1)


class ConversionReport(BaseModel):
    period_start: str
    period_end: str
    total_sessions: int
    analyses_started: int
    scenes_created: int
    renders_submitted: int
    checkout_initiated: int
    funnel: list[FunnelStep]
    avg_items_per_scene: float
    most_viewed_categories: list[str]


class AnalyticsService:
    async def style_trends(self, tenant_id: str, days: int = 30) -> list[StyleTrend]:
        # Replace with real aggregation query against events/analytics table
        return [
            StyleTrend(style=StyleTag.JAPANDI, analyses_count=1847, week_over_week_delta=+18.4, top_items=[]),
            StyleTrend(style=StyleTag.WABI_SABI, analyses_count=1203, week_over_week_delta=+31.2, top_items=[]),
            StyleTrend(style=StyleTag.SCANDINAVIAN, analyses_count=3412, week_over_week_delta=+4.1, top_items=[]),
            StyleTrend(style=StyleTag.INDUSTRIAL, analyses_count=982, week_over_week_delta=-3.7, top_items=[]),
            StyleTrend(style=StyleTag.ART_DECO, analyses_count=641, week_over_week_delta=+9.8, top_items=[]),
        ]

    async def conversion_report(self, tenant_id: str, days: int = 30) -> ConversionReport:
        now = datetime.now(timezone.utc)
        start = (now - timedelta(days=days)).isoformat()
        sessions = 24_800
        analyses = 18_340
        scenes = 11_620
        renders = 6_890
        checkout = 3_215

        return ConversionReport(
            period_start=start,
            period_end=now.isoformat(),
            total_sessions=sessions,
            analyses_started=analyses,
            scenes_created=scenes,
            renders_submitted=renders,
            checkout_initiated=checkout,
            funnel=[
                FunnelStep(step="visit",           users=sessions, drop_off_rate=0.00),
                FunnelStep(step="analysis",        users=analyses, drop_off_rate=round(1 - analyses / sessions, 3)),
                FunnelStep(step="scene_created",   users=scenes,   drop_off_rate=round(1 - scenes / analyses, 3)),
                FunnelStep(step="render",          users=renders,  drop_off_rate=round(1 - renders / scenes, 3)),
                FunnelStep(step="checkout",        users=checkout, drop_off_rate=round(1 - checkout / renders, 3)),
            ],
            avg_items_per_scene=7.3,
            most_viewed_categories=["sofa", "coffee_table", "lamp", "bookshelf", "armchair"],
        )
