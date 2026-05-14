from __future__ import annotations
from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl
from typing import Annotated


class FurnitureCategory(StrEnum):
    SOFA = "sofa"
    ARMCHAIR = "armchair"
    BED = "bed"
    WARDROBE = "wardrobe"
    DINING_TABLE = "dining_table"
    COFFEE_TABLE = "coffee_table"
    DESK = "desk"
    BOOKSHELF = "bookshelf"
    LAMP = "lamp"
    SIDEBOARD = "sideboard"
    DECOR = "decor"


class StyleTag(StrEnum):
    SCANDINAVIAN = "scandinavian"
    INDUSTRIAL = "industrial"
    MINIMALIST = "minimalist"
    BOHEMIAN = "bohemian"
    CLASSIC = "classic"
    LOFT = "loft"
    CONTEMPORARY = "contemporary"
    ART_DECO = "art_deco"
    JAPANDI = "japandi"
    WABI_SABI = "wabi_sabi"


class MaterialTag(StrEnum):
    SOLID_WOOD = "solid_wood"
    MDF = "mdf"
    METAL = "metal"
    FABRIC = "fabric"
    LEATHER = "leather"
    GLASS = "glass"
    MARBLE = "marble"
    RATTAN = "rattan"
    CONCRETE = "concrete"


class Dimensions(BaseModel):
    width_cm: float = Field(gt=0)
    depth_cm: float = Field(gt=0)
    height_cm: float = Field(gt=0)


class ColorVariant(BaseModel):
    id: str
    name: str
    hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    thumbnail_url: str
    model_3d_url: str | None = None
    in_stock: bool


class CatalogItemBase(BaseModel):
    sku: str
    name: str
    brand: str
    category: FurnitureCategory
    style_tags: list[StyleTag]
    material_tags: list[MaterialTag]
    price_usd: Annotated[float, Field(ge=0)]
    dimensions: Dimensions
    description: str = ""
    color_variants: list[ColorVariant] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class CatalogItemCreate(CatalogItemBase):
    thumbnail_url: str
    model_3d_url: str | None = None


class CatalogItem(CatalogItemBase):
    id: str
    tenant_id: str
    thumbnail_url: str
    model_3d_url: str | None = None
    embedding_id: str | None = None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class CatalogSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    categories: list[FurnitureCategory] = Field(default_factory=list)
    style_tags: list[StyleTag] = Field(default_factory=list)
    material_tags: list[MaterialTag] = Field(default_factory=list)
    price_min: float | None = None
    price_max: float | None = None
    in_stock_only: bool = False
    limit: Annotated[int, Field(ge=1, le=100)] = 20


class CatalogSearchResult(BaseModel):
    item: CatalogItem
    score: Annotated[float, Field(ge=0.0, le=1.0)]
    matched_by: str
