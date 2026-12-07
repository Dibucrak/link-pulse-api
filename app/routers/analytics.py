from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.analytics import LinkAnalyticsResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/v1/links", tags=["Analytics"])


@router.get("/{link_id}/analytics", response_model=LinkAnalyticsResponse)
def get_link_analytics(
    link_id: UUID,
    top_referrers: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LinkAnalyticsResponse:
    return AnalyticsService(db).get_link_analytics(
        current_user.id,
        link_id,
        top_referrers_limit=top_referrers,
    )
