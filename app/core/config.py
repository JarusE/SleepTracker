import logging
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)
_CONFIG_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_NAME: str = "Sleep Tracker"
    SERVICE_ROLE: str | None = None
    DEBUG: bool = True
    JWT_SECRET: str = "dev-secret"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5433/sleep"
    SUPABASE_URL: str | None = None
    SUPABASE_KEY: str | None = None
    SUPABASE_SERVICE_ROLE_KEY: str | None = None
    SENTRY_DSN: str | None = None
    SENTRY_ENVIRONMENT: str = "development"
    REDIS_URL: str | None = None
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    LOG_LEVEL: str = "INFO"
    LOG_JSON: bool = True
    GCP_PROJECT: str = ""
    GCP_LOCATION: str = "us-central1"
    GOOGLE_APPLICATION_CREDENTIALS: str | None = None
    GOOGLE_APPLICATION_CREDENTIALS_JSON: str | None = None
    GEMINI_MODEL: str | None = None
    JWT_ALG: str = "HS256"
    BACKEND_URL: str = "http://127.0.0.1:8001"
    BOT_TOKEN: str | None = None
    TELEGRAM_WEBHOOK_SECRET: str | None = None
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    METRICS_TOKEN: str | None = None
    model_config = SettingsConfigDict(
        env_file=str(_CONFIG_ROOT / ".env"), env_file_encoding="utf-8"
    )

    @model_validator(mode="after")
    def apply_local_docker_defaults(self) -> "Settings":
        if self.APP_ENV != "local_docker":
            return self
        if (
            self.DATABASE_URL
            == "postgresql+psycopg2://postgres:postgres@localhost:5433/sleep"
        ):
            self.DATABASE_URL = "postgresql+psycopg2://postgres:postgres@db:5432/sleep"
        if not self.REDIS_URL and self.REDIS_HOST == "localhost":
            self.REDIS_HOST = "redis"
            self.REDIS_PORT = 6379
        if self.BACKEND_URL == "http://127.0.0.1:8001":
            self.BACKEND_URL = "http://backend:8001"
        return self

    @model_validator(mode="after")
    def validate_gcp_project(self) -> "Settings":
        if self.SERVICE_ROLE == "bot":
            return self
        if not (self.GCP_PROJECT or "").strip():
            raise ValueError("GCP_PROJECT must be set for API / AI services")
        return self

    @model_validator(mode="after")
    def validate_jwt_secret(self) -> "Settings":
        if self.SERVICE_ROLE == "bot":
            return self
        if not self.DEBUG and self.JWT_SECRET == "dev-secret":
            raise ValueError(
                "JWT_SECRET must be set to a secure value in production (DEBUG=False)"
            )
        if not self.DEBUG and len(self.JWT_SECRET) < 32:
            logger.warning(
                "JWT_SECRET is shorter than 32 characters. Consider using a longer secret for production."
            )
        return self


settings = Settings()
