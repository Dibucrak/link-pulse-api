from datetime import date
from uuid import UUID

from pydantic import BaseModel


class DailyClickStat(BaseModel):
    date: date
    clicks: int


class ReferrerStat(BaseModel):
    referrer: str
    clicks: int


class LinkAnalyticsResponse(BaseModel):
    link_id: UUID
    code: str
    original_url: str
    total_clicks: int
    unique_clicks: int
    clicks_by_day: list[DailyClickStat]
    top_referrers: list[ReferrerStat]
