from __future__ import annotations
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.catalog.models import CatalogItem, CatalogItemCreate, CatalogSearchRequest, CatalogSearchResult
from app.core.config import get_settings

settings = get_settings()


class CatalogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def insert(self, tenant_id: str, data: CatalogItemCreate, embedding: list[float]) -> CatalogItem:
        import uuid
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc).isoformat()
        item_id = str(uuid.uuid4())

        await self._session.execute(
            text("""
                INSERT INTO catalog_items
                    (id, tenant_id, sku, name, brand, category, style_tags, material_tags,
                     price_usd, dimensions, description, thumbnail_url, model_3d_url,
                     color_variants, tags, embedding, created_at, updated_at)
                VALUES
                    (:id, :tenant_id, :sku, :name, :brand, :category, :style_tags, :material_tags,
                     :price_usd, :dimensions, :description, :thumbnail_url, :model_3d_url,
                     :color_variants, :tags, :embedding, :created_at, :updated_at)
            """),
            {
                "id": item_id,
                "tenant_id": tenant_id,
                "sku": data.sku,
                "name": data.name,
                "brand": data.brand,
                "category": data.category.value,
                "style_tags": [t.value for t in data.style_tags],
                "material_tags": [m.value for m in data.material_tags],
                "price_usd": data.price_usd,
                "dimensions": data.dimensions.model_dump(),
                "description": data.description,
                "thumbnail_url": data.thumbnail_url,
                "model_3d_url": data.model_3d_url,
                "color_variants": [v.model_dump() for v in data.color_variants],
                "tags": data.tags,
                "embedding": str(embedding),
                "created_at": now,
                "updated_at": now,
            },
        )
        await self._session.flush()
        return await self.get_by_id(tenant_id, item_id)  # type: ignore[return-value]

    async def get_by_id(self, tenant_id: str, item_id: str) -> CatalogItem | None:
        result = await self._session.execute(
            text("SELECT * FROM catalog_items WHERE id = :id AND tenant_id = :tenant_id"),
            {"id": item_id, "tenant_id": tenant_id},
        )
        row = result.mappings().one_or_none()
        return CatalogItem(**row) if row else None

    async def vector_search(
        self,
        tenant_id: str,
        query_embedding: list[float],
        req: CatalogSearchRequest,
    ) -> list[CatalogSearchResult]:
        filters = ["tenant_id = :tenant_id"]
        params: dict[str, Any] = {"tenant_id": tenant_id, "embedding": str(query_embedding), "limit": req.limit}

        if req.categories:
            filters.append("category = ANY(:categories)")
            params["categories"] = [c.value for c in req.categories]

        if req.style_tags:
            filters.append("style_tags && :style_tags")
            params["style_tags"] = [t.value for t in req.style_tags]

        if req.price_min is not None:
            filters.append("price_usd >= :price_min")
            params["price_min"] = req.price_min

        if req.price_max is not None:
            filters.append("price_usd <= :price_max")
            params["price_max"] = req.price_max

        if req.in_stock_only:
            filters.append("EXISTS (SELECT 1 FROM jsonb_array_elements(color_variants) v WHERE (v->>'in_stock')::bool)")

        where = " AND ".join(filters)

        rows = await self._session.execute(
            text(f"""
                SELECT *, 1 - (embedding <=> :embedding::vector) AS score
                FROM catalog_items
                WHERE {where}
                ORDER BY embedding <=> :embedding::vector
                LIMIT :limit
            """),
            params,
        )

        return [
            CatalogSearchResult(item=CatalogItem(**{k: v for k, v in row.items() if k != "score"}), score=row["score"], matched_by="vector")
            for row in rows.mappings().all()
        ]
