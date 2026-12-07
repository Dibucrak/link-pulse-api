from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "LinkPulse API"
    app_version: str = "1.0.0"
    environment: str = "development"
    base_url: str = "http://localhost:8000"

    database_url: str = Field(
        default="postgresql+psycopg://linkpulse:linkpulse@localhost:5432/linkpulse",
        alias="DATABASE_URL",
    )

    jwt_secret: str = Field(alias="JWT_SECRET", min_length=32)
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_expire_minutes: int = Field(default=60 * 24, alias="JWT_EXPIRE_MINUTES")

    ip_hash_salt: str = Field(alias="IP_HASH_SALT", min_length=16)
    short_code_length: int = Field(default=7, ge=5, le=12, alias="SHORT_CODE_LENGTH")
    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        alias="CORS_ORIGINS",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
