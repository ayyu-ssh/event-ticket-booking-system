"""FastAPI application factory and entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401
from app.api.routes import auth, bookings, events
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.db.session import create_session_factory, get_db
from app.services.auth_service import ensure_admin_user


def _seed_default_admin(application: FastAPI) -> None:
    """Seed the configured admin user using either test-overridden or default DB session."""
    settings = get_settings()
    override = application.dependency_overrides.get(get_db)
    if override is not None:
        db_gen = override()
        db = next(db_gen)
        try:
            ensure_admin_user(db, settings)
        finally:
            db_gen.close()
        return

    session_local = create_session_factory()
    db = session_local()
    try:
        ensure_admin_user(db, settings)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Ensure initial admin account exists on startup."""
    _seed_default_admin(application)
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    application.include_router(auth.router)
    application.include_router(events.router)
    application.include_router(bookings.router)

    @application.get("/api/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return application


app = create_app()

