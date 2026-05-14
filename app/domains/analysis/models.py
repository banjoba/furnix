from __future__ import annotations
from enum import StrEnum
from pydantic import BaseModel, Field
from typing import Annotated

from app.domains.catalog.models import FurnitureCategory, MaterialTag, StyleTag


class LightingCondition(StrEnum):
    NATURAL_BRIGHT = "natural_bright"
    NATURAL_SOFT = "natural_soft"
    ARTIFICIAL_WARM = "artificial_warm"
    ARTIFICIAL_COOL = "artificial_cool"
    MIXED = "mixed"
    LOW = "low"


class RoomType(StrEnum):
    LIVING_ROOM = "living_room"
    BEDROOM = "bedroom"
    KITCHEN = "kitchen"
    DINING_ROOM = "dining_room"
    HOME_OFFICE = "home_office"
    HALLWAY = "hallway"
    BATHROOM = "bathroom"


Confidence = Annotated[float, Field(ge=0.0, le=1.0)]


class BoundingBox(BaseModel):
    x: Annotated[float, Field(ge=0, le=1)]
    y: Annotated[float, Field(ge=0, le=1)]
    width: Annotated[float, Field(ge=0, le=1)]
    height: Annotated[float, Field(ge=0, le=1)]


class DominantColor(BaseModel):
    hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    name: str
    weight: Annotated[float, Field(ge=0, le=1)]


class EstimatedDimensions(BaseModel):
    width_cm: float
    depth_cm: float
    height_cm: float
    method: str = "perspective_estimation"


class DetectedObject(BaseModel):
    id: str
    category: FurnitureCategory
    label: str
    confidence: Confidence
    bounding_box: BoundingBox
    style_tags: list[StyleTag]
    material_tags: list[MaterialTag]
    colors: list[DominantColor]
    dimensions: EstimatedDimensions | None = None
    catalog_matches: list[str] = Field(default_factory=list, description="IDs of matched catalog items")


class RoomAnalysis(BaseModel):
    type: RoomType
    lighting: LightingCondition
    dominant_style: StyleTag
    dominant_style_confidence: Confidence
    palette: list[DominantColor]
    area_sqm_estimate: float | None = None
    style_breakdown: dict[str, float] = Field(default_factory=dict, description="Style tag → probability")


class AnalysisRequest(BaseModel):
    image_url: str | None = None
    image_base64: str | None = None
    tenant_id: str | None = None
    detect_dimensions: bool = False
    match_catalog: bool = True
    catalog_limit: Annotated[int, Field(ge=1, le=10)] = 3


class AnalysisResult(BaseModel):
    job_id: str
    image_url: str
    objects: list[DetectedObject]
    room: RoomAnalysis
    style_prompt: str = Field(description="GPT-generated style description for design assistant context")
    processing_ms: int
    model: str
