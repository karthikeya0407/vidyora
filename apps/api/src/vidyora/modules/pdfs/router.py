"""Web addresses for the PDF reader. They only ever act on the logged-in person."""

from typing import Annotated
from urllib.parse import unquote
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response

from vidyora.core.request_size import one_more_file
from vidyora.modules.identity.dependencies import CurrentUser, DatabaseSession
from vidyora.modules.pdfs import service
from vidyora.modules.pdfs.schemas import (
    NoteChange,
    NoteInput,
    NoteOutput,
    PdfOutput,
    PdfSummary,
    PlaceInput,
    Shelf,
)

router = APIRouter(prefix="/pdfs", tags=["pdfs"])


async def read_upload(request: Request, user: CurrentUser) -> bytes:
    """Stops as soon as a file is too large, instead of first reading all of it."""
    if int(request.headers.get("content-length") or 0) > service.LARGEST_FILE:
        raise service.TOO_LARGE
    content = bytearray()
    async with one_more_file(user.id):
        async for part in request.stream():
            content += part
            if len(content) > service.LARGEST_FILE:
                raise service.TOO_LARGE
    return bytes(content)


@router.get("")
def read_shelf(user: CurrentUser, session: DatabaseSession) -> Shelf:
    return service.get_shelf(session, user.id)


@router.post("", status_code=201, response_model=PdfSummary)
def add(
    content: Annotated[bytes, Depends(read_upload)],
    user: CurrentUser,
    session: DatabaseSession,
    # In a header, percent-encoded, so that names never end up in addresses and logs.
    x_file_name: Annotated[str, Header(max_length=3000)] = "",
) -> object:
    return service.add(session, user.id, unquote(x_file_name), content)


@router.get("/{pdf_id}", response_model=PdfOutput)
def read(pdf_id: UUID, user: CurrentUser, session: DatabaseSession) -> object:
    return service.get(session, user.id, pdf_id)


@router.get("/{pdf_id}/file")
def read_file(pdf_id: UUID, user: CurrentUser, session: DatabaseSession) -> Response:
    return Response(
        service.get_file(session, user.id, pdf_id),
        media_type="application/pdf",
        # Opened directly, the file is saved instead of shown, so it never acts as part of VIDYORA.
        headers={"Content-Disposition": "attachment", "Content-Security-Policy": "sandbox"},
    )


@router.put("/{pdf_id}/place", status_code=204)
def keep_place(pdf_id: UUID, data: PlaceInput, user: CurrentUser, session: DatabaseSession) -> None:
    service.keep_place(session, user.id, pdf_id, data)


@router.post("/{pdf_id}/delete", status_code=204)
def delete_pdf(pdf_id: UUID, user: CurrentUser, session: DatabaseSession) -> None:
    service.delete_pdf(session, user.id, pdf_id)


@router.post("/{pdf_id}/notes", status_code=201, response_model=NoteOutput)
def add_note(pdf_id: UUID, data: NoteInput, user: CurrentUser, session: DatabaseSession) -> object:
    return service.add_note(session, user.id, pdf_id, data)


@router.put("/{pdf_id}/notes/{note_id}", status_code=204)
def change_note(
    pdf_id: UUID, note_id: UUID, data: NoteChange, user: CurrentUser, session: DatabaseSession
) -> None:
    service.change_note(session, user.id, pdf_id, note_id, data.text)


@router.post("/{pdf_id}/notes/{note_id}/delete", status_code=204)
def delete_note(pdf_id: UUID, note_id: UUID, user: CurrentUser, session: DatabaseSession) -> None:
    service.delete_note(session, user.id, pdf_id, note_id)
