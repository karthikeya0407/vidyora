"""Web addresses for controlling your own data."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Response

from vidyora.core.mail import Mailer, get_mailer
from vidyora.modules.identity.dependencies import (
    AppSettings,
    CurrentUser,
    DatabaseSession,
    clear_session_cookie,
)
from vidyora.modules.privacy import service
from vidyora.modules.privacy.schemas import DeleteAccountInput, ExportOutput, NameInput

router = APIRouter(prefix="/privacy", tags=["your data"])


@router.put("/name", status_code=204)
def change_name(data: NameInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.rename(session, user, data.display_name)


@router.get("/export")
def export(user: CurrentUser, session: DatabaseSession, response: Response) -> ExportOutput:
    response.headers["Content-Disposition"] = 'attachment; filename="vidyora-my-data.json"'
    return service.export(session, user)


@router.post("/delete-account", status_code=204)
def delete_account(
    data: DeleteAccountInput,
    user: CurrentUser,
    session: DatabaseSession,
    settings: AppSettings,
    response: Response,
    mailer: Annotated[Mailer, Depends(get_mailer)],
    tasks: BackgroundTasks,
) -> None:
    mail = service.delete_account(session, user, data.password)
    clear_session_cookie(response, settings)
    tasks.add_task(mailer.send, mail)
