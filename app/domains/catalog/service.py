from __future__ import annotations
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.exceptions import not_found
from app.domains.catalog.models import (
    CatalogItem,
    CatalogItemCreate,
    CatalogSearchRequest,
    CatalogSearchResult,
)
from app.domains.catalog.repository import CatalogRepository

settings = get_settings()


class CatalogService:
    def __init__(self, repo: CatalogRepository) -> None:
        self._repo = repo
        self._ai = AsyncOpenAI(api_key=settings.openai_api_key)

    async def add_item(self, tenant_id: str, data: CatalogItemCreate) -> CatalogItem:
        embedding = await self._embed(self._item_text(data))
        return await self._repo.insert(tenant_id, data, embedding)

    async def get_item(self, tenant_id: str, item_id: str) -> CatalogItem:
        item = await self._repo.get_by_id(tenant_id, item_id)
        if not item:
            raise not_found("catalog_item", item_id)
        return item

    async def search(self, tenant_id: str, req: CatalogSearchRequest) -> list[CatalogSearchResult]:
        query_embedding = await self._embed(req.query)
        return await self._repo.vector_search(tenant_id, query_embedding, req)

    async def _embed(self, text: str) -> list[float]:
        response = await self._ai.embeddings.create(
            model=settings.openai_embedding_model,
            input=text,
            dimensions=settings.openai_embedding_dimensions,
        )
        return response.data[0].embedding

    def _item_text(self, item: CatalogItemCreate) -> str:
        parts = [
            item.name,
            item.brand,
            item.category.value,
            " ".join(item.style_tags),
            " ".join(item.material_tags),
            item.description,
        ]
        return " | ".join(p for p in parts if p)
