from __future__ import annotations
from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    app_name: str = "Furnix"
    app_version: str = "1.0.0"
    environment: str = "development"

    # Auth
    jwt_secret: str = Field(default="change-me-in-production", min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7

    # OpenAI
    openai_api_key: str = ""
    openai_vision_model: str = "gpt-4o"
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-large"
    openai_embedding_dimensions: int = 1536

    # Database (PostgreSQL + pgvector)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/furnix"
    db_pool_size: int = 20
    db_max_overflow: int = 10

    # Redis
    redis_url: str = "redis://localhost:6379"
    redis_render_queue: str = "furnix:render"
    redis_events_channel: str = "furnix:events"

    # Storage
    s3_bucket: str = "furnix-assets"
    s3_region: str = "eu-central-1"
    cdn_base_url: str = "https://cdn.furnix.ai"

    # Tuning
    analysis_confidence_threshold: float = 0.72
    catalog_search_top_k: int = 20
    scene_max_items: int = 60
    max_image_mb: int = 20

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def stub_ai(self) -> bool:
        return not self.is_production and not self.openai_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
