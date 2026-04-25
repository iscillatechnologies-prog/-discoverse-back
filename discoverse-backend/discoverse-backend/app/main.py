"""Discoverse AI FastAPI entrypoint."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.models.db import init_db
from app.api import auth, chat, conversations, artifacts

configure_logging()
log = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("startup")
    await init_db()
    yield
    log.info("shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth.router)
    app.include_router(chat.router)
    app.include_router(conversations.router)
    app.include_router(artifacts.router)

    @app.get("/health")
    async def health():
        return JSONResponse({"status": "ok", "name": settings.app_name})

    app.mount("/metrics", make_asgi_app())
    return app


app = create_app()
