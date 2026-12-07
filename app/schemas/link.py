import re
from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

ALIAS_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,40}$")
RESERVED_ALIASES = frozenset({"api", "docs", "redoc", "openapi.json", "health", "metrics"})


class LinkCreateRequest(BaseModel):
    original_url: HttpUrl
    custom_alias: str | None = Field(default=None, min_length=3, max_length=40)
    title: str | None = Field(default=None, max_length=160)
    expires_at: datetime | None = None

    @field_validator("custom_alias")
    @classmethod
    def validate_alias(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not ALIAS_PATTERN.match(cleaned):
            raise ValueError("Alias must be 3-40 alphanumeric, hyphen, or underscore characters")
        if cleaned.lower() in RESERVED_ALIASES:
            raise ValueError(f"Alias '{cleaned}' is reserved")
        return cleaned

    @field_validator("expires_at")
    @classmethod
    def validate_future_expiry(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        normalized = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
        if normalized <= datetime.now(UTC):
            raise ValueError("expires_at must be in the future")
        return normalized


class LinkUpdateRequest(BaseModel):
    original_url: HttpUrl | None = None
    title: str | None = Field(default=None, max_length=160)
    is_active: bool | None = None
    expires_at: datetime | None = None


class LinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    short_url: str
    original_url: str
    title: str | None
    is_active: bool
    is_expired: bool
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PaginatedLinksResponse(BaseModel):
    items: list[LinkResponse]
    page: int
    size: int
    total: int
    total_pages: int
