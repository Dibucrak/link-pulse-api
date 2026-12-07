from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.link import (
    LinkCreateRequest,
    LinkResponse,
    LinkUpdateRequest,
    PaginatedLinksResponse,
)
from app.services.link_service import LinkService

router = APIRouter(prefix="/api/v1/links", tags=["Short Links"])


@router.post("", response_model=LinkResponse, status_code=status.HTTP_201_CREATED)
def create_link(
    payload: LinkCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LinkResponse:
    return LinkService(db).create(current_user.id, payload)


@router.get("", response_model=PaginatedLinksResponse)
def list_links(
    include_inactive: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedLinksResponse:
    return LinkService(db).list_owned(
        current_user.id,
        include_inactive=include_inactive,
        page=page,
        size=size,
    )


@router.get("/{link_id}", response_model=LinkResponse)
def get_link(
    link_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LinkResponse:
    return LinkService(db).get_owned(current_user.id, link_id)


@router.patch("/{link_id}", response_model=LinkResponse)
def update_link(
    link_id: UUID,
    payload: LinkUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LinkResponse:
    return LinkService(db).update(current_user.id, link_id, payload)


@router.delete("/{link_id}", response_model=LinkResponse)
def deactivate_link(
    link_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LinkResponse:
    """Soft-delete (deactivate) a short link so future visits return HTTP 410 Gone."""
    return LinkService(db).deactivate(current_user.id, link_id)
