from __future__ import annotations

from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "LostRevenue"
    APP_ENV: str = "development"
    APP_URL: str = "http://localhost:3000"
    API_URL: str = "http://localhost:8000"

    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-64chars-min-00000000"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8080"

    DATABASE_URL: str = "sqlite:///./lostrevenue.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    USE_CELERY: bool = False

    BROWSER_WORKER_URL: str = "http://browser-worker:8001"
    BROWSER_WORKER_TOKEN: str = "dev-browser-worker-token"
    SCAN_TIMEOUT_SECONDS: int = 20
    SCAN_MAX_PAGES: int = 10
    SCAN_MAX_RESPONSE_BYTES: int = 5 * 1024 * 1024

    STORAGE_BACKEND: str = "local"
    STORAGE_LOCAL_PATH: str = "./storage"

    # Optional Local AI (Ollama)
    OLLAMA_ENABLED: bool = False
    OLLAMA_BASE_URL: str = "http://ollama:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # Google OAuth 2.0 Sign-In
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:3000/auth/google/callback"

    # Backend-only Payment Provider (never exposed by name to UI)
    PAYMENT_PROVIDER: str = "local"  # "pesapal" | "local"
    PESAPAL_ENV: str = "sandbox"     # "sandbox" | "live"
    PESAPAL_CONSUMER_KEY: str = ""
    PESAPAL_CONSUMER_SECRET: str = ""
    PESAPAL_IPN_ID: str = ""
    PESAPAL_CALLBACK_URL: str = "http://localhost:3000/dashboard/billing?checkout=complete"
    PESAPAL_IPN_URL: str = "http://localhost:8000/api/v1/billing/webhooks/provider"
    PESAPAL_CURRENCY: str = "USD"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def google_oauth_enabled(self) -> bool:
        return bool(self.GOOGLE_CLIENT_ID.strip() and self.GOOGLE_CLIENT_SECRET.strip())

    @property
    def pesapal_base_url(self) -> str:
        if self.PESAPAL_ENV.lower() == "live":
            return "https://pay.pesapal.com/v3"
        return "https://cybqa.pesapal.com/pesapalv3"


@lru_cache
def get_settings() -> Settings:
    return Settings()
