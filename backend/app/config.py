"""Environment-driven application settings without import-time side effects."""

from dataclasses import dataclass
import os
from pathlib import Path


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _csv(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    value = os.getenv(name)
    if value is None:
        return default
    return tuple(item.strip().rstrip("/") for item in value.split(",") if item.strip())


DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://localhost:4173")


@dataclass(frozen=True)
class Settings:
    database_url: str = "sqlite:///./backend/smart_road.db"
    jwt_secret: str = "change-this-development-secret"
    access_token_minutes: int = 30
    api_key_pepper: str = "change-this-device-key-pepper"
    seed_development_data: bool = False
    upload_dir: Path = Path("backend/uploads")
    max_upload_bytes: int = 8 * 1024 * 1024
    telemetry_past_hours: int = 24
    telemetry_future_minutes: int = 5
    device_offline_seconds: int = 120
    rdd_weights_path: str | None = None
    maintenance_model_path: str | None = None
    cors_origins: tuple[str, ...] = DEFAULT_CORS_ORIGINS
    environment: str = "development"

    @classmethod
    def from_env(cls) -> "Settings":
        settings = cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            jwt_secret=os.getenv("JWT_SECRET", cls.jwt_secret),
            access_token_minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "30")),
            api_key_pepper=os.getenv("API_KEY_PEPPER", cls.api_key_pepper),
            seed_development_data=_bool("SEED_DEVELOPMENT_DATA"),
            upload_dir=Path(os.getenv("UPLOAD_DIR", str(cls.upload_dir))),
            max_upload_bytes=int(os.getenv("MAX_UPLOAD_BYTES", str(cls.max_upload_bytes))),
            telemetry_past_hours=int(os.getenv("TELEMETRY_PAST_HOURS", "24")),
            telemetry_future_minutes=int(os.getenv("TELEMETRY_FUTURE_MINUTES", "5")),
            device_offline_seconds=int(os.getenv("DEVICE_OFFLINE_SECONDS", "120")),
            rdd_weights_path=os.getenv("RDD_WEIGHTS_PATH") or None,
            maintenance_model_path=os.getenv("MAINTENANCE_MODEL_PATH") or None,
            cors_origins=_csv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS),
            environment=os.getenv("ENVIRONMENT", "development"),
        )
        if settings.environment.lower() == "production":
            if settings.jwt_secret == cls.jwt_secret or settings.api_key_pepper == cls.api_key_pepper:
                raise RuntimeError("Production requires custom JWT_SECRET and API_KEY_PEPPER")
            if settings.seed_development_data:
                raise RuntimeError("Development seed data cannot be enabled in production")
        return settings
