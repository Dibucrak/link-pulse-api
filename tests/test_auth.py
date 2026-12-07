from fastapi.testclient import TestClient


def test_register_login_and_me_flow(client: TestClient) -> None:
    payload = {
        "full_name": "Alice Engineer",
        "email": "alice@linkpulse.dev",
        "password": "StrongPassword123!",
    }
    reg = client.post("/api/v1/auth/register", json=payload)
    assert reg.status_code == 201
    body = reg.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "alice@linkpulse.dev"

    # Duplicate email returns 409 with consistent error envelope
    dup = client.post("/api/v1/auth/register", json=payload)
    assert dup.status_code == 409
    assert dup.json()["code"] == "CONFLICT"

    # Valid login succeeds
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "ALICE@linkpulse.dev", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # Wrong password returns 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@linkpulse.dev", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["code"] == "UNAUTHORIZED"

    # Protected /me rejects unauthenticated requests
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401
    assert unauth.json()["code"] == "UNAUTHORIZED"

    # Protected /me succeeds with JWT Bearer token
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Alice Engineer"


def test_validation_error_format(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": "A", "email": "invalid-email", "password": "123"},
    )
    assert resp.status_code == 422
    data = resp.json()
    assert data["code"] == "VALIDATION_ERROR"
    assert "errors" in data
    assert "email" in data["errors"]
    assert "password" in data["errors"]
