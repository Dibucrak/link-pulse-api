import math
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, GoneError, NotFoundError
from app.core.security import generate_base62_code
from app.models.short_link import ShortLink
from app.repositories.link_repository import LinkRepository
from app.schemas.link import (
    LinkCreateRequest,
    LinkResponse,
    LinkUpdateRequest,
    PaginatedLinksResponse,
)

MAX_CODE_GENERATION_ATTEMPTS = 8


class LinkService:
    def __init__(self, db: Session) -> None:
        self.link_repo = LinkRepository(db)

    def create(self, owner_id: UUID, payload: LinkCreateRequest) -> LinkResponse:
        code = self._resolve_unique_code(payload.custom_alias)
        link = ShortLink(
            owner_id=owner_id,
            code=code,
            original_url=str(payload.original_url),
            title=payload.title.strip() if payload.title else None,
            is_active=True,
            expires_at=payload.expires_at,
        )
        saved = self.link_repo.create(link)
        return self._to_response(saved)

    def list_owned(
        self,
        owner_id: UUID,
        *,
        include_inactive: bool = False,
        page: int = 1,
        size: int = 20,
    ) -> PaginatedLinksResponse:
        items, total = self.link_repo.list_by_owner(
            owner_id,
            include_inactive=include_inactive,
            page=page,
            size=size,
        )
        total_pages = math.ceil(total / size) if total > 0 else 0
        return PaginatedLinksResponse(
            items=[self._to_response(item) for item in items],
            page=page,
            size=size,
            total=total,
            total_pages=total_pages,
        )

    def get_owned(self, owner_id: UUID, link_id: UUID) -> LinkResponse:
        return self._to_response(self._find_owned(owner_id, link_id))

    def update(self, owner_id: UUID, link_id: UUID, payload: LinkUpdateRequest) -> LinkResponse:
        link = self._find_owned(owner_id, link_id)
        if payload.original_url is not None:
            link.original_url = str(payload.original_url)
        if payload.title is not None:
            link.title = payload.title.strip() or None
        if payload.is_active is not None:
            link.is_active = payload.is_active
        if payload.expires_at is not None:
            exp = payload.expires_at
            link.expires_at = exp if exp.tzinfo is not None else exp.replace(tzinfo=UTC)
        link.updated_at = datetime.now(UTC)
        return self._to_response(self.link_repo.save(link))

    def deactivate(self, owner_id: UUID, link_id: UUID) -> LinkResponse:
        link = self._find_owned(owner_id, link_id)
        link.is_active = False
        link.updated_at = datetime.now(UTC)
        return self._to_response(self.link_repo.save(link))

    def resolve_for_redirect(self, code: str) -> ShortLink:
        link = self.link_repo.get_by_code(code)
        if link is None:
            raise NotFoundError(f"Short link '{code}' was not found")
        if not link.is_active:
            raise GoneError(f"Short link '{code}' has been deactivated")
        if link.is_expired():
            raise GoneError(f"Short link '{code}' has expired")
        return link

    def _find_owned(self, owner_id: UUID, link_id: UUID) -> ShortLink:
        link = self.link_repo.get_by_id_and_owner(link_id, owner_id)
        if link is None:
            raise NotFoundError(f"Short link '{link_id}' not found")
        return link

    def _resolve_unique_code(self, custom_alias: str | None) -> str:
        if custom_alias is not None:
            if self.link_repo.exists_by_code(custom_alias):
                raise ConflictError(f"Alias '{custom_alias}' is already in use")
            return custom_alias

        for _ in range(MAX_CODE_GENERATION_ATTEMPTS):
            candidate = generate_base62_code()
            if not self.link_repo.exists_by_code(candidate):
                return candidate
        raise ConflictError("Failed to generate a unique short code; please retry")

    def _to_response(self, link: ShortLink) -> LinkResponse:
        base_url = get_settings().base_url.rstrip("/")
        return LinkResponse(
            id=link.id,
            code=link.code,
            short_url=f"{base_url}/{link.code}",
            original_url=link.original_url,
            title=link.title,
            is_active=link.is_active,
            is_expired=link.is_expired(),
            expires_at=link.expires_at,
            created_at=link.created_at,
            updated_at=link.updated_at,
        )
