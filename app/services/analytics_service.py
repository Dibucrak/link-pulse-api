from datetime import UTC, datetime
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.core.exceptions import NotFoundError
from app.core.security import hash_ip_address
from app.models.click_event import ClickEvent
from app.repositories.click_repository import ClickRepository
from app.repositories.link_repository import LinkRepository
from app.schemas.analytics import DailyClickStat, LinkAnalyticsResponse, ReferrerStat


def normalize_referrer(raw_referrer: str | None) -> str | None:
    if not raw_referrer:
        return None
    cleaned = raw_referrer.strip()
    if not cleaned:
        return None
    parsed = urlparse(cleaned)
    if parsed.netloc:
        return parsed.netloc.lower()
    return cleaned[:512]


def record_click_in_background(
    session_factory: sessionmaker[Session],
    *,
    short_link_id: UUID,
    ip_address: str | None,
    user_agent: str | None,
    referrer: str | None,
) -> None:
    """Persist click telemetry in an isolated session after the redirect response is sent."""
    session = session_factory()
    try:
        event = ClickEvent(
            short_link_id=short_link_id,
            clicked_at=datetime.now(UTC),
            ip_hash=hash_ip_address(ip_address),
            user_agent=user_agent[:1000] if user_agent else None,
            referrer=normalize_referrer(referrer),
        )
        ClickRepository(session).create(event)
    finally:
        session.close()


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.link_repo = LinkRepository(db)
        self.click_repo = ClickRepository(db)

    def get_link_analytics(
        self,
        owner_id: UUID,
        link_id: UUID,
        *,
        top_referrers_limit: int = 10,
    ) -> LinkAnalyticsResponse:
        link = self.link_repo.get_by_id_and_owner(link_id, owner_id)
        if link is None:
            raise NotFoundError(f"Short link '{link_id}' not found")

        total_clicks, unique_clicks = self.click_repo.count_total_and_unique(link.id)
        daily_rows = self.click_repo.clicks_by_day(link.id)
        referrer_rows = self.click_repo.top_referrers(link.id, limit=top_referrers_limit)

        return LinkAnalyticsResponse(
            link_id=link.id,
            code=link.code,
            original_url=link.original_url,
            total_clicks=total_clicks,
            unique_clicks=unique_clicks,
            clicks_by_day=[DailyClickStat(date=day, clicks=cnt) for day, cnt in daily_rows],
            top_referrers=[ReferrerStat(referrer=ref, clicks=cnt) for ref, cnt in referrer_rows],
        )
