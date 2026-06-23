from sqlmodel import SQLModel, create_engine, Session
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)
_db_url = settings.DATABASE_URL
_is_sqlite = _db_url.startswith("sqlite")
_engine_kwargs = {"echo": settings.DEBUG, "pool_pre_ping": not _is_sqlite}
if _is_sqlite:
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs.update(
        pool_size=5,
        max_overflow=10,
        connect_args={"connect_timeout": 10, "options": "-c statement_timeout=30000"},
    )
engine = create_engine(_db_url, **_engine_kwargs)


def get_session():
    with Session(engine) as session:
        yield session


def check_connection():
    try:
        from sqlmodel import text

        with Session(engine) as session:
            session.exec(text("SELECT 1"))
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False
