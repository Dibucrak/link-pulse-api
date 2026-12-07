# LinkPulse API

Production-grade URL shortening and click analytics microservice built with **Python 3.11+**, **FastAPI**, **SQLAlchemy 2.0**, **Pydantic v2**, **Alembic**, **PostgreSQL**, and **PyJWT + bcrypt**.

## Features

- **JWT Authentication & Tenant Isolation:** Account registration and login backed by direct `bcrypt` password hashing and `PyJWT` bearer tokens, enforcing strict per-user ownership on every link and analytics query.
- **Short Links Management:** Collision-checked **Base62** short code generation, optional custom aliases (with reserved-path protection), optional UTC expiration timestamps, strict `http`/`https` URL validation, pagination, and soft deactivation (`DELETE` → `410 Gone`).
- **Low-Latency Redirect & Non-Blocking Telemetry:** Public `GET /{code}` responds immediately with `307 Temporary Redirect` and records click metadata (`clicked_at`, `user_agent`, normalized `referrer`, and salted **SHA-256 IP hash**) via FastAPI `BackgroundTasks` in an isolated DB session. Returns `404` for unknown codes and `410 Gone` for deactivated or expired links.
- **Click Analytics API:** `GET /api/v1/links/{id}/analytics` returns total clicks, estimated unique clicks (distinct salted IP hashes), daily click breakdown, and top referrers.
- **Consistent JSON Error Handling:** Global handlers normalize domain, HTTP, and Pydantic validation errors into structured error responses.

## Architecture

```mermaid
flowchart LR
    Client["Client / Visitor"] -->|"GET /{code}"| Redirect["Redirect Router (307)"]
    Client -->|"REST + Bearer JWT"| API["Auth / Links / Analytics Routers"]
    Redirect -->|"BackgroundTasks"| Telemetry["Isolated Session Click Writer"]
    API --> Services["Service Layer (Auth, Link, Analytics)"]
    Services --> Repos["Repository Layer (SQLAlchemy 2.0)"]
    Telemetry --> Repos
    Repos --> DB[("PostgreSQL 16 + Alembic")]
```

## Technical Decisions

- **Why Base62 (`0-9A-Za-z`, default 7 chars)?** 62^7 ≈ 3.52 trillion URL-safe combinations without hyphens or ambiguous punctuation, generated via `secrets.choice` with collision checks against a unique index on `short_links.code`.
- **Why FastAPI `BackgroundTasks` with an isolated session?** Persisting click telemetry after flushing the `307` response keeps redirect latency minimal while avoiding closed-session bugs by opening a dedicated short-lived SQLAlchemy session inside the background worker.
- **Why salted SHA-256 IP hashing?** Enables accurate `unique_clicks` estimation (`COUNT(DISTINCT ip_hash)`) without storing raw visitor IP addresses in the database.
- **Why direct `bcrypt` + `PyJWT`?** Avoids legacy `passlib` compatibility breaks with `bcrypt>=4.1` on Python 3.12+ while keeping the auth footprint minimal and auditable.
- **Schema Design:** Three normalized tables (`users`, `short_links`, `click_events`) with composite indexes on `(owner_id, is_active)` for active pagination and `(short_link_id, clicked_at)` for fast daily analytics rollups.

## Quick Start (Docker Compose)

1. Create `.env` from `.env.example` and replace `POSTGRES_PASSWORD`, `JWT_SECRET` (32+ chars), and `IP_HASH_SALT` (16+ chars):

```bash
cp .env.example .env
```

2. Build and start FastAPI + PostgreSQL (Alembic migrations run automatically on container startup):

```bash
docker compose up --build
```

- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **Health Check:** `http://localhost:8000/health`

## Local Development (Without Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Quick local run (with SQLite for instant Swagger preview, or point DATABASE_URL to PostgreSQL)
export DATABASE_URL="sqlite:///./linkpulse.db"
export JWT_SECRET="$(openssl rand -hex 32)"
export IP_HASH_SALT="$(openssl rand -hex 16)"

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## Example `curl` Workflow

```bash
# 1. Register and capture JWT token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Joaquin Macedo","email":"joaquin@example.com","password":"StrongPassword123!"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. Create a short link with custom alias
LINK_ID=$(curl -s -X POST http://localhost:8000/api/v1/links \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"original_url":"https://github.com/Dibucrak","custom_alias":"dibucrak","title":"GitHub"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 3. Trigger redirect (307) & background telemetry
curl -i http://localhost:8000/dibucrak -H "Referer: https://www.linkedin.com/in/jmacedom"

# 4. Inspect aggregated analytics
curl -s http://localhost:8000/api/v1/links/$LINK_ID/analytics \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

## Testing & Code Quality

Tests run against an isolated in-memory SQLite database with full dependency injection overrides (including `BackgroundTasks`), requiring zero external services:

```bash
ruff check .
pytest -v
```

## AWS Deployment Blueprint

- **Compute:** Build `Dockerfile`, push to **Amazon ECR**, and deploy to **AWS App Runner** or **Amazon ECS (Fargate)** behind an ALB with `/health` configured as the health check endpoint.
- **Database:** Run **Amazon RDS for PostgreSQL 16** in private subnets; execute `alembic upgrade head` in a release task or container entrypoint.
- **Secrets:** Store `DATABASE_URL`, `JWT_SECRET`, and `IP_HASH_SALT` in **AWS Secrets Manager** and inject them as container environment variables.
- **Scale-out Path:** For high-volume redirect workloads, front `GET /{code}` with **Amazon CloudFront** or add **Amazon ElastiCache (Redis)** as a read-through cache for hot short codes and an SQS buffer for click ingestion.
