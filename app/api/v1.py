from fastapi import APIRouter

from app.domains.analysis.router import router as analysis_router
from app.domains.assistant.router import router as assistant_router
from app.domains.catalog.router import router as catalog_router
from app.domains.render.router import router as render_router
from app.domains.scene.router import router as scene_router
from app.domains.analytics.router import router as analytics_router

router = APIRouter(prefix="/v1")

router.include_router(analysis_router)
router.include_router(catalog_router)
router.include_router(scene_router)
router.include_router(render_router)
router.include_router(assistant_router)
router.include_router(analytics_router)
