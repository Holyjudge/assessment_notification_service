from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    APP_ENV: str = "development"
    SECRET_KEY: str = "supersecretkey123"

    DATABASE_URL: str
    SYNC_DATABASE_URL: str

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    RATE_LIMIT_MAX: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 3600

    MAX_RETRIES: int = 3
    RETRY_BASE_DELAY: int = 2

    WEBHOOK_TIMEOUT_SECONDS: int = 5

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()