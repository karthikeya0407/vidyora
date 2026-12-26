"""Web addresses for health checks."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from vidyora.core.database import get_session
from vidyora.modules.system.schemas import Liveness, Readiness
from vidyora.modules.system.service import check_readiness

router = APIRouter(prefix="/health", tags=["system"])


@router.get("/live")
def live() -> Liveness:
    """Is the backend program running?"""
    return Liveness()


@router.get("/ready", responses={503: {"model": Readiness}})
def ready(response: Response, session: Annotated[Session, Depends(get_session)]) -> Readiness:
    """Can the backend reach a prepared database?"""
    result = check_readiness(session)
    if result.status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
