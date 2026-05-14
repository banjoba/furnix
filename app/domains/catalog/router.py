from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import CurrentUser
from app.domains.catalog.models import CatalogItem, CatalogItemCreate, CatalogSearchRequest, CatalogSearchResult
from app.domains.catalog.repository import CatalogRepository
from app.domains.catalog.service import CatalogService

router = APIRouter(prefix="/catalog", tags=["Catalog"])


def _service(session: AsyncSession = Depends(get_session)) -> CatalogService:
    return CatalogService(CatalogRepository(session))


@router.post("/items", response_model=CatalogItem, status_code=status.HTTP_201_CREATED)
async def add_item(
    body: CatalogItemCreate,
    user: CurrentUser,
    service: CatalogService = Depends(_service),
) -> CatalogItem:
    return await service.add_item(user.tenant_id, body)


@router.get("/items/{item_id}", response_model=CatalogItem)
async def get_item(
    item_id: str,
    user: CurrentUser,
    service: CatalogService = Depends(_service),
) -> CatalogItem:
    return await service.get_item(user.tenant_id, item_id)


@router.post("/search", response_model=list[CatalogSearchResult])
async def search_catalog(
    body: CatalogSearchRequest,
    user: CurrentUser,
    service: CatalogService = Depends(_service),
) -> list[CatalogSearchResult]:
    return await service.search(user.tenant_id, body)
