from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve repository root (.env lives at E:\Mini-Hacker-News\.env).
# Repo layout gives apps/backend/app/core/config.py parents[4] == repo root;
# in containers the file is /app/app/core/config.py (only 4 parents), so guard it.
_CONFIG_PARENTS = Path(__file__).resolve().parents
ROOT_ENV_FILE = (
    _CONFIG_PARENTS[4] / ".env" if len(_CONFIG_PARENTS) > 4 else Path("/nonexistent/.env")
)

WEAK_SECRET_MARKERS = ("change_me", "dev-only", "secret", "example", "default")


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    AUTH_COOKIE_NAME: str = "mhn_access_token"
    AUTH_COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"

    model_config = SettingsConfigDict(
        env_file=ROOT_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        """Reject missing, short, or placeholder SECRET_KEY values in production."""
        if not self.SECRET_KEY or not self.SECRET_KEY.strip():
            raise ValueError("SECRET_KEY must not be empty.")

        if self.APP_ENV.strip().lower() == "production":
            lowered = self.SECRET_KEY.lower()
            if len(self.SECRET_KEY.strip()) < 32 or any(
                marker in lowered for marker in WEAK_SECRET_MARKERS
            ):
                raise ValueError(
                    "Production SECRET_KEY must be at least 32 characters and not a default placeholder."
                )

        return self

    @property
    def cookie_secure(self) -> bool:
        """Set Secure cookie flag in production environments."""
        return self.APP_ENV.strip().lower() == "production"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return parsed, non-empty CORS origin URLs.

        Loopback origins are dropped in production so local-dev origins can
        never be combined with a production deployment.
        """
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        if self.APP_ENV.strip().lower() == "production":
            origins = [
                origin
                for origin in origins
                if urlparse(origin).hostname not in {"localhost", "127.0.0.1", "::1"}
            ]
        return origins


settings = Settings()
