"""Database configuration and session management for LibraVoice.

Uses SQLite by default for local development and is structured with SQLAlchemy
so migrating to PostgreSQL only requires updating DATABASE_URL and installing
a PostgreSQL driver (e.g., psycopg).
"""

import os
from collections.abc import Generator
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

DEFAULT_DATABASE_URL = "sqlite:///./libravoice.db"


def get_database_url() -> str:
    """Return the configured database URL, defaulting to local SQLite."""
    url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL).strip() or DEFAULT_DATABASE_URL
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def _build_engine_kwargs(database_url: str) -> dict[str, Any]:
    """Build SQLAlchemy engine keyword arguments appropriate for the backend."""
    if database_url.startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False},
        }
    return {
        "pool_pre_ping": True,
    }


DATABASE_URL = get_database_url()
engine = create_engine(DATABASE_URL, **_build_engine_kwargs(DATABASE_URL))

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Provide a scoped database session per FastAPI request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create database tables, upgrade legacy schemas if needed, and seed data."""
    from datetime import datetime, timezone

    import models  # noqa: F401 - registers ORM models with Base.metadata
    from seed import seed_library_data

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    if "books" in existing_tables:
        book_cols = {col["name"] for col in inspector.get_columns("books")}
        if "branch" not in book_cols or "book_copies" not in existing_tables:
            raise RuntimeError("Legacy catalogue schema requires an offline migration. Existing tables were preserved.")

    if "call_sessions" in existing_tables:
        call_cols = {col["name"] for col in inspector.get_columns("call_sessions")}
        if "call_id" not in call_cols or "transcript_entries" in existing_tables:
            raise RuntimeError("Legacy call schema requires an offline migration. Existing tables were preserved.")

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        seed_library_data(db)

        # Recover any calls left IN_PROGRESS after an unexpected server restart
        stale_calls = (
            db.query(models.CallSession)
            .filter(models.CallSession.status == "IN_PROGRESS")
            .all()
        )
        if stale_calls:
            now = datetime.now(timezone.utc)
            for call in stale_calls:
                started = call.started_at
                if started.tzinfo is None:
                    started = started.replace(tzinfo=timezone.utc)
                call.ended_at = now
                call.duration_seconds = max(0, int((now - started).total_seconds()))
                call.status = "DISCONNECTED"
                call.disconnect_reason = "Server restarted while call was in progress."
            db.commit()


def check_database_health() -> tuple[bool, str]:
    """Verify database connectivity and return (is_healthy, dialect_name)."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, engine.dialect.name
    except Exception:
        return False, engine.dialect.name
