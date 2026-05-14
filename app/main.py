from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import router as v1_router
from app.core.config import get_settings
from app.core.events import bus

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await bus.connect_redis()
    yield
    await bus.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Furnix API",
        version=settings.app_version,
        description="""
## Furnix — AI Furniture Visualization Platform

Furnix helps furniture retailers turn casual browsers into confident buyers
through AI-powered room analysis and immersive 3D scene composition.

### Flow

```
Upload photo → Vision analysis → 3D scene → Recommendations → Photorealistic render → Purchase
```

### Key capabilities

| Module | What it does |
|---|---|
| **Analysis** | GPT-4o Vision detects every piece of furniture with style, materials, colors and bounding boxes |
| **Catalog** | pgvector semantic search — find visually similar items from your product catalog |
| **Scene Studio** | Build 3D room layouts; real-time collaborative editing over WebSocket |
| **Render Queue** | Async photorealistic render jobs with progress polling |
| **Design Assistant** | Streaming AI consultant (GPT-4o-mini) with full room + scene context |
| **Analytics** | Style trends, conversion funnel, per-tenant dashboards |

### Authentication

All endpoints require `Authorization: Bearer <jwt>`.
        """.strip(),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["https://furnix.ai", "https://app.furnix.ai"] if settings.is_production else ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(v1_router)

    @app.get("/health", include_in_schema=False)
    async def health() -> dict:
        return {"status": "ok", "version": settings.app_version, "env": settings.environment}

    return app


app = create_app()
