from fastapi import APIRouter, BackgroundTasks, Depends, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_db
from app.routers.deps import get_session_factory
from app.services.analytics_service import record_click_in_background
from app.services.link_service import LinkService

router = APIRouter(tags=["Redirect"])


def _extract_client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


@router.get("/{code}", status_code=status.HTTP_307_TEMPORARY_REDIRECT)
def redirect_to_target(
    code: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    session_factory: sessionmaker[Session] = Depends(get_session_factory),
) -> RedirectResponse:
    link = LinkService(db).resolve_for_redirect(code)

    background_tasks.add_task(
        record_click_in_background,
        session_factory,
        short_link_id=link.id,
        ip_address=_extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        referrer=request.headers.get("referer"),
    )

    return RedirectResponse(
        url=link.original_url,
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )
