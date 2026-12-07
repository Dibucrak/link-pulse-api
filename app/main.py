from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.routers import analytics, auth, links, redirect


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "High-throughput URL shortening and click analytics microservice built with "
            "FastAPI, SQLAlchemy 2.0, PostgreSQL, Alembic, and PyJWT."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": settings.app_name, "version": settings.app_version}

    app.include_router(auth.router)
    app.include_router(links.router)
    app.include_router(analytics.router)
    # Register catch-all redirect route last so /docs, /health, and /api/v1/* take precedence
    app.include_router(redirect.router)

    return app


app = create_app()
