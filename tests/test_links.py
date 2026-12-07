from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_short_link_crud_pagination_and_tenant_isolation(client: TestClient) -> None:
    headers_a = register_and_login(client, email="owner.a@linkpulse.dev")
    headers_b = register_and_login(client, full_name="Owner B", email="owner.b@linkpulse.dev")

    # Auto-generated Base62 code
    created = client.post(
        "/api/v1/links",
        headers=headers_a,
        json={"original_url": "https://github.com/Dibucrak", "title": "GitHub Profile"},
    )
    assert created.status_code == 201
    link_data = created.json()
    assert len(link_data["code"]) == 7
    assert link_data["short_url"] == f"http://testserver/{link_data['code']}"
    assert link_data["is_active"] is True
    assert link_data["is_expired"] is False
    link_id = link_data["id"]

    # Custom alias with future expiration
    future_exp = (datetime.now(UTC) + timedelta(days=7)).isoformat()
    custom = client.post(
        "/api/v1/links",
        headers=headers_a,
        json={
            "original_url": "https://www.linkedin.com/in/jmacedom",
            "custom_alias": "joaquin-cv",
            "title": "LinkedIn",
            "expires_at": future_exp,
        },
    )
    assert custom.status_code == 201
    assert custom.json()["code"] == "joaquin-cv"

    # Duplicate custom alias rejected with 409
    dup_alias = client.post(
        "/api/v1/links",
        headers=headers_b,
        json={"original_url": "https://example.com", "custom_alias": "joaquin-cv"},
    )
    assert dup_alias.status_code == 409

    # Tenant isolation: user B cannot read or modify user A's link
    assert client.get(f"/api/v1/links/{link_id}", headers=headers_b).status_code == 404
    patch_other = client.patch(
        f"/api/v1/links/{link_id}",
        headers=headers_b,
        json={"title": "Hacked"},
    )
    assert patch_other.status_code == 404

    # Pagination returns user A's 2 links
    page1 = client.get("/api/v1/links?page=1&size=1", headers=headers_a)
    assert page1.status_code == 200
    assert page1.json()["total"] == 2
    assert page1.json()["total_pages"] == 2
    assert len(page1.json()["items"]) == 1

    # Soft delete deactivates link and excludes it from active listing by default
    deleted = client.delete(f"/api/v1/links/{link_id}", headers=headers_a)
    assert deleted.status_code == 200
    assert deleted.json()["is_active"] is False

    active_only = client.get("/api/v1/links", headers=headers_a)
    assert active_only.json()["total"] == 1

    with_inactive = client.get("/api/v1/links?include_inactive=true", headers=headers_a)
    assert with_inactive.json()["total"] == 2


def test_url_and_alias_validation(client: TestClient) -> None:
    headers = register_and_login(client, email="validator@linkpulse.dev")

    # Reject non-http(s) URL schemes
    bad_url = client.post(
        "/api/v1/links",
        headers=headers,
        json={"original_url": "javascript:alert(1)"},
    )
    assert bad_url.status_code == 422

    # Reject reserved alias
    reserved = client.post(
        "/api/v1/links",
        headers=headers,
        json={"original_url": "https://example.com", "custom_alias": "docs"},
    )
    assert reserved.status_code == 422

    # Reject past expiration date
    past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
    expired = client.post(
        "/api/v1/links",
        headers=headers,
        json={"original_url": "https://example.com", "expires_at": past},
    )
    assert expired.status_code == 422
