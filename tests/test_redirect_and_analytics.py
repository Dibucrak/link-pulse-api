from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models.short_link import ShortLink
from tests.conftest import register_and_login


def test_redirect_records_background_telemetry_and_analytics(client: TestClient) -> None:
    headers = register_and_login(client, email="analytics@linkpulse.dev")

    created = client.post(
        "/api/v1/links",
        headers=headers,
        json={
            "original_url": "https://github.com/Dibucrak/client-ledger",
            "custom_alias": "client-ledger",
        },
    )
    assert created.status_code == 201
    link_id = created.json()["id"]

    # Simulate 3 clicks from 2 unique IPs with different referrers
    r1 = client.get(
        "/client-ledger",
        follow_redirects=False,
        headers={
            "X-Forwarded-For": "203.0.113.10",
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://www.linkedin.com/in/jmacedom",
        },
    )
    assert r1.status_code == 307
    assert r1.headers["location"] == "https://github.com/Dibucrak/client-ledger"

    r2 = client.get(
        "/client-ledger",
        follow_redirects=False,
        headers={
            "X-Forwarded-For": "203.0.113.10",
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://www.linkedin.com/feed/",
        },
    )
    assert r2.status_code == 307

    r3 = client.get(
        "/client-ledger",
        follow_redirects=False,
        headers={
            "X-Forwarded-For": "198.51.100.42",
            "User-Agent": "curl/8.7.1",
        },
    )
    assert r3.status_code == 307

    # Verify aggregated analytics
    stats = client.get(f"/api/v1/links/{link_id}/analytics", headers=headers)
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_clicks"] == 3
    assert data["unique_clicks"] == 2
    assert len(data["clicks_by_day"]) == 1
    assert data["clicks_by_day"][0]["clicks"] == 3
    assert data["top_referrers"] == [
        {"referrer": "www.linkedin.com", "clicks": 2},
        {"referrer": "Direct", "clicks": 1},
    ]

    # Analytics endpoint enforces tenant isolation
    other_headers = register_and_login(client, full_name="Other", email="other@linkpulse.dev")
    other_stats = client.get(f"/api/v1/links/{link_id}/analytics", headers=other_headers)
    assert other_stats.status_code == 404


def test_redirect_returns_404_and_410_for_missing_inactive_or_expired(
    client: TestClient,
    db_session_factory: sessionmaker[Session],
) -> None:
    headers = register_and_login(client, email="status@linkpulse.dev")

    # Non-existent code -> 404
    missing = client.get("/does-not-exist", follow_redirects=False)
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"

    # Deactivated link -> 410 Gone
    res_inactive = client.post(
        "/api/v1/links",
        headers=headers,
        json={"original_url": "https://example.com/inactive", "custom_alias": "temp-off"},
    )
    link_id = res_inactive.json()["id"]
    client.delete(f"/api/v1/links/{link_id}", headers=headers)

    gone_inactive = client.get("/temp-off", follow_redirects=False)
    assert gone_inactive.status_code == 410
    assert gone_inactive.json()["code"] == "GONE"

    # Expired link -> 410 Gone
    res_exp = client.post(
        "/api/v1/links",
        headers=headers,
        json={"original_url": "https://example.com/expired", "custom_alias": "exp-link"},
    )
    exp_id = UUID(res_exp.json()["id"])
    with db_session_factory() as session:
        link = session.get(ShortLink, exp_id)
        assert link is not None
        link.expires_at = datetime.now(UTC) - timedelta(minutes=5)
        session.commit()

    gone_expired = client.get("/exp-link", follow_redirects=False)
    assert gone_expired.status_code == 410
    assert gone_expired.json()["code"] == "GONE"
