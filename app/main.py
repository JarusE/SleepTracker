import asyncio
import contextlib
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError
from app.api.middleware import (
    SecurityHeadersMiddleware,
    logging_middleware,
    performance_middleware,
    rate_limit_middleware,
)
from app.core.config import settings
from app.core.logging import setup_logging
from app.db import engine
from app.domain.models import SQLModel
from app.api.routers import (
    advice,
    admin,
    ai_analysis,
    analytics,
    audit,
    auth,
    coach,
    export,
    goals,
    language,
    reminders,
    sessions,
    stats,
    users,
)
from app.routers import cron, telegram_webhook

setup_logging(log_level=settings.LOG_LEVEL, json_output=settings.LOG_JSON)
logger = logging.getLogger(__name__)
if settings.SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.SENTRY_ENVIRONMENT,
            integrations=[FastApiIntegration(), SqlalchemyIntegration()],
            traces_sample_rate=0.1,
            profiles_sample_rate=0.1,
        )
        logger.info("Sentry initialized for error tracking")
    except ImportError:
        logger.warning("Sentry SDK not installed. Install with: pip install sentry-sdk")
    except Exception as e:
        logger.error(f"Failed to initialize Sentry: {e}")


async def _register_telegram_webhook_background() -> None:
    try:
        await telegram_webhook.register_telegram_webhook()
    except Exception as e:
        logger.error("Telegram webhook registration failed: %s", e, exc_info=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.workers.scheduler import start_scheduler, stop_scheduler

    webhook_task: asyncio.Task | None = None
    if (settings.BOT_TOKEN or "").strip():
        webhook_task = asyncio.create_task(_register_telegram_webhook_background())
    if settings.SERVICE_ROLE != "bot" and settings.APP_ENV != "production":
        try:
            start_scheduler()
        except Exception as e:
            logger.error("Scheduler startup failed: %s", e, exc_info=True)
    yield
    if webhook_task and (not webhook_task.done()):
        webhook_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await webhook_task
    if settings.SERVICE_ROLE != "bot" and settings.APP_ENV != "production":
        stop_scheduler()
    await telegram_webhook.shutdown_telegram_webhook()


app = FastAPI(
    title=settings.APP_NAME,
    description="\n    ## Sleep Tracker API\n\n    Multi-channel cloud platform for sleep tracking and AI-powered coaching.\n\n    ### Features\n    - Sleep session tracking\n    - Goal setting and monitoring\n    - Bedtime reminders\n    - Statistics and analytics\n    - AI-generated recommendations (Vertex AI)\n    - Sleep pattern analysis\n    - Data export (CSV, JSON)\n\n    ### Integrations\n    - Telegram Bot (Aiogram)\n    - Web Interface (React)\n    - Google Cloud Vertex AI (Gemini)\n    ",
    version="2.1.0",
    contact={"name": "Sleep Tracker API Support"},
    license_info={"name": "MIT"},
    redirect_slashes=False,
    lifespan=lifespan,
)
cors_origins = [
    origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SecurityHeadersMiddleware)


@app.middleware("http")
async def logging_mw(request: Request, call_next):
    return await logging_middleware(request, call_next)


@app.middleware("http")
async def performance(request: Request, call_next):
    return await performance_middleware(request, call_next)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    return await rate_limit_middleware(request, call_next)


if settings.DEBUG and "supabase" not in settings.DATABASE_URL.lower():
    SQLModel.metadata.create_all(engine)
    logger.warning(
        "Auto-creating database tables (DEBUG mode). Use Alembic migrations in production."
    )
elif "supabase" in settings.DATABASE_URL.lower():
    logger.info(
        "Using Supabase database. Make sure migrations are applied: alembic upgrade head"
    )
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(sessions.router)
app.include_router(stats.router)
app.include_router(advice.router)
app.include_router(goals.router)
app.include_router(reminders.router)
app.include_router(coach.router)
app.include_router(export.router)
app.include_router(ai_analysis.router)
app.include_router(admin.router)
app.include_router(language.router)
app.include_router(analytics.router)
app.include_router(audit.router)
app.include_router(telegram_webhook.router)
app.include_router(cron.router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(
        f"Validation error: {exc.errors()}", extra={"path": request.url.path}
    )
    content = {"detail": exc.errors()}
    if settings.DEBUG:
        content["body"] = exc.body
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder(content),
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.error(
        f"Database error: {exc}", exc_info=exc, extra={"path": request.url.path}
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Database error occurred"},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        f"Unhandled exception: {exc}",
        exc_info=exc,
        extra={"path": request.url.path, "method": request.method},
    )
    content = {"detail": "Internal server error"}
    if settings.DEBUG:
        content["type"] = type(exc).__name__
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content=content
    )


@app.get("/health")
def health():
    from app.db import check_connection
    from app.services.advice_generator import get_ai_metrics
    from app.services.cache import cache

    db_status = check_connection()
    cache_status = "connected"
    try:
        cache.set("health_check", "ok", ttl=10)
        cache.get("health_check")
    except Exception:
        cache_status = "disconnected"
    ai_metrics = get_ai_metrics()
    telegram_status = "configured" if (settings.BOT_TOKEN or "").strip() else "disabled"
    return {
        "ok": True,
        "status": "healthy" if db_status else "degraded",
        "database": "connected" if db_status else "disconnected",
        "cache": cache_status,
        "telegram_bot": telegram_status,
        "telegram_mode": "webhook" if telegram_status == "configured" else None,
        "ai_service": {
            "status": (
                "operational" if ai_metrics["success_rate_percent"] > 80 else "degraded"
            ),
            "success_rate": ai_metrics["success_rate_percent"],
        },
    }


@app.get("/metrics")
def metrics(x_metrics_token: str | None = Header(default=None)):
    from app.services.advice_generator import get_ai_metrics

    if (
        not settings.DEBUG
        and settings.METRICS_TOKEN
        and (x_metrics_token != settings.METRICS_TOKEN)
    ):
        raise HTTPException(status_code=403, detail="Forbidden")
    return {"ai_service": get_ai_metrics()}


if not settings.DEBUG:
    frontend_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "frontend", "dist"
    )
    if os.path.exists(frontend_path):
        app.mount("/", StaticFiles(directory=frontend_path, html=True), name="static")
