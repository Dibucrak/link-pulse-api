from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.click_event import ClickEvent


class ClickRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, event: ClickEvent) -> ClickEvent:
        self.db.add(event)
        self.db.commit()
        return event

    def count_total_and_unique(self, short_link_id: UUID) -> tuple[int, int]:
        stmt = select(
            func.count(ClickEvent.id),
            func.count(func.distinct(ClickEvent.ip_hash)),
        ).where(ClickEvent.short_link_id == short_link_id)
        row = self.db.execute(stmt).one()
        return int(row[0] or 0), int(row[1] or 0)

    def clicks_by_day(self, short_link_id: UUID) -> list[tuple[date, int]]:
        day_expr = func.date(ClickEvent.clicked_at)
        stmt = (
            select(day_expr.label("day"), func.count(ClickEvent.id).label("clicks"))
            .where(ClickEvent.short_link_id == short_link_id)
            .group_by(day_expr)
            .order_by(day_expr.asc())
        )
        results: list[tuple[date, int]] = []
        for raw_day, count in self.db.execute(stmt).all():
            parsed_day = date.fromisoformat(raw_day) if isinstance(raw_day, str) else raw_day
            results.append((parsed_day, int(count)))
        return results

    def top_referrers(self, short_link_id: UUID, limit: int = 10) -> list[tuple[str, int]]:
        ref_expr = func.coalesce(ClickEvent.referrer, "Direct")
        stmt = (
            select(ref_expr.label("ref"), func.count(ClickEvent.id).label("clicks"))
            .where(ClickEvent.short_link_id == short_link_id)
            .group_by(ref_expr)
            .order_by(func.count(ClickEvent.id).desc(), ref_expr.asc())
            .limit(limit)
        )
        return [(str(ref), int(count)) for ref, count in self.db.execute(stmt).all()]
