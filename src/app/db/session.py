"""SQLAlchemy engine and request-scoped session management."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine(database_url: str | None = None) -> Engine:
    """Create and cache a SQLAlchemy engine for the configured PostgreSQL database."""
    url = database_url or get_settings().database_url
    return create_engine(url, pool_pre_ping=True)


def create_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    """Return a configured sessionmaker bound to the given engine."""
    target_engine = engine or get_engine()
    return sessionmaker(autocommit=False, autoflush=False, bind=target_engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session per request."""
    session_local = create_session_factory()
    db = session_local()
    try:
        yield db
    finally:
        db.close()

