from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.short_link import ShortLink


class LinkRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_code(self, code: str) -> ShortLink | None:
        return self.db.scalar(select(ShortLink).where(ShortLink.code == code))

    def get_by_id_and_owner(self, link_id: UUID, owner_id: UUID) -> ShortLink | None:
        stmt = select(ShortLink).where(
            ShortLink.id == link_id,
            ShortLink.owner_id == owner_id,
        )
        return self.db.scalar(stmt)

    def exists_by_code(self, code: str) -> bool:
        stmt = select(func.count(ShortLink.id)).where(ShortLink.code == code)
        return (self.db.scalar(stmt) or 0) > 0

    def list_by_owner(
        self,
        owner_id: UUID,
        *,
        include_inactive: bool,
        page: int,
        size: int,
    ) -> tuple[list[ShortLink], int]:
        conditions = [ShortLink.owner_id == owner_id]
        if not include_inactive:
            conditions.append(ShortLink.is_active.is_(True))

        count_stmt = select(func.count(ShortLink.id)).where(*conditions)
        total = self.db.scalar(count_stmt) or 0

        stmt = (
            select(ShortLink)
            .where(*conditions)
            .order_by(ShortLink.created_at.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        items = list(self.db.scalars(stmt).all())
        return items, total

    def create(self, link: ShortLink) -> ShortLink:
        self.db.add(link)
        self.db.commit()
        self.db.refresh(link)
        return link

    def save(self, link: ShortLink) -> ShortLink:
        self.db.add(link)
        self.db.commit()
        self.db.refresh(link)
        return link
