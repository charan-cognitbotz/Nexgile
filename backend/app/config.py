from functools import lru_cache
import json
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    APP_NAME: str = "NEXGILE FactoryIQ Portal"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "sqlite:///./factoryiq.db"

    SECRET_KEY: str = "change-this-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    UPLOAD_DIR: str = "./uploads"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        raw = (self.CORS_ORIGINS or "").strip()
        parsed: List[str] = []
        if raw.startswith("["):
            try:
                loaded = json.loads(raw)
                if isinstance(loaded, list):
                    parsed = [str(item) for item in loaded]
            except json.JSONDecodeError:
                parsed = raw.split(",")
        else:
            parsed = raw.split(",")

        origins = [
            o.strip().strip('"').strip("'").rstrip("/")
            for o in parsed
            if o and o.strip()
        ]
        if self.APP_ENV.lower() == "production":
            origins = [o for o in origins if o != "*"]
            if not origins or all("localhost" in o or "127.0.0.1" in o for o in origins):
                origins = ["https://nexgile-frontend1.vercel.app"]
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
