"""Application configuration loaded from environment variables."""
from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    app_name: str = "Discoverse AI Backend"
    environment: str = "production"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: List[str] = Field(default_factory=lambda: ["*"])

    # Auth
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    # Postgres
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/discoverse"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Weaviate
    weaviate_url: str = "http://localhost:8080"
    weaviate_api_key: str | None = None

    # AI providers
    openai_api_key: str | None = None
    google_api_key: str | None = None
    anthropic_api_key: str | None = None

    # Default models per agent
    model_router_default: str = "gpt-5-mini"
    model_research: str = "gemini-2.5-pro"
    model_builder: str = "gpt-5"
    model_analyst: str = "gemini-2.5-pro"
    model_assistant: str = "gemini-2.5-flash"

    # Sandbox
    docker_sandbox_image: str = "python:3.11-slim"
    docker_sandbox_timeout: int = 30
    docker_sandbox_memory: str = "256m"
    docker_sandbox_cpus: float = 0.5

    # Browser
    playwright_headless: bool = True
    playwright_timeout: int = 30000


@lru_cache
def get_settings() -> Settings:
    return Settings()
