"""Keeps a student's PDFs, their place in each one, and their notes."""

from collections.abc import Sequence
from threading import BoundedSemaphore
from uuid import UUID

from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.core.settings import get_settings
from vidyora.modules.identity.rate_limits import PDF_NOTES, PDF_UPLOADS, allow
from vidyora.modules.pdfs.models import Pdf, PdfFile, PdfNote
from vidyora.modules.pdfs.schemas import NoteInput, PlaceInput, Shelf

MB = 1024 * 1024
LARGEST_FILE = get_settings().pdf_largest_mb * MB
SPACE = get_settings().pdf_space_mb * MB
MOST_NOTES = 1000

# Saving or reading a file briefly needs several times its size in memory. Others wait their turn.
few_at_once = BoundedSemaphore(2)

TOO_LARGE = AppError(
    413, "too_large", f"This PDF is larger than {LARGEST_FILE // MB} MB. Choose a smaller one."
)
NO_SPACE = AppError(
    409,
    "no_space",
    f"Your {SPACE // MB} MB of space is full. Delete a PDF, or a chat with photos or pages.",
)
VIDYORA_IS_FULL = AppError(
    503,
    "vidyora_is_full",
    "VIDYORA has no room for more files right now. Everything else still works.",
)
NOT_FOUND = AppError(404, "pdf_not_found", "This PDF is not in your list.")
NOTE_NOT_FOUND = AppError(404, "note_not_found", "This note no longer exists.")


def title_from(file_name: str) -> str:
    """ "C:\\books\\Biology.pdf" becomes "Biology"."""
    name = file_name.replace("\\", "/").rsplit("/", 1)[-1]
    name = " ".join("".join(c if c.isprintable() else " " for c in name).split())
    return name.removesuffix(".pdf").removesuffix(".PDF").strip()[:150] or "Untitled"


def get_shelf(session: Session, user_id: UUID) -> Shelf:
    pdfs = all_pdfs(session, user_id)
    return Shelf.model_validate(
        {
            "pdfs": pdfs,
            "used": used_space(session, user_id),
            "space": SPACE,
            "largest_file": LARGEST_FILE,
        },
        from_attributes=True,
    )


def used_space(session: Session, user_id: UUID) -> int:
    """PDFs and the pictures in chats share one space."""
    pdfs = select(func.coalesce(func.sum(Pdf.size), 0)).where(Pdf.user_id == user_id)
    # Counted by the database, so the pictures themselves are not read. The chat is built on
    # top of this module, so its table is only named here.
    pictures = text(
        "SELECT coalesce(sum(octet_length(picture)), 0) FROM chat_pages WHERE user_id = :user"
    )
    return int(session.scalar(pdfs) or 0) + int(session.scalar(pictures, {"user": user_id}) or 0)


def check_space(session: Session, user_id: UUID, more: int) -> None:
    """Refuses files before the student's space, or the whole database, is full."""
    if used_space(session, user_id) + more > SPACE:
        raise NO_SPACE
    size = session.scalar(select(func.pg_database_size(func.current_database())))
    if (size or 0) + more > get_settings().files_until_mb * MB:
        raise VIDYORA_IS_FULL


def add(session: Session, user_id: UUID, file_name: str, content: bytes) -> Pdf:
    # Readers accept a little text before the PDF begins, so we do too.
    if b"%PDF-" not in content[:1024]:
        raise AppError(415, "not_a_pdf", "This file is not a PDF. Choose another one.")
    if not allow(session, PDF_UPLOADS, str(user_id)):
        raise AppError(429, "too_many_uploads", "You’ve added many PDFs today. Try again tomorrow.")
    # One upload at a time for each student, so two together cannot go over the limit.
    session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(str(user_id), 9))))
    check_space(session, user_id, len(content))
    pdf = Pdf(user_id=user_id, title=title_from(file_name), size=len(content))
    session.add(pdf)
    session.flush()
    with few_at_once:
        session.add(PdfFile(pdf_id=pdf.id, user_id=user_id, content=content))
        session.commit()
    return pdf


def get(session: Session, user_id: UUID, pdf_id: UUID) -> Pdf:
    pdf = session.scalar(select(Pdf).where(Pdf.id == pdf_id, Pdf.user_id == user_id))
    if pdf is None:
        raise NOT_FOUND
    return pdf


def get_file(session: Session, user_id: UUID, pdf_id: UUID) -> bytes:
    with few_at_once:
        content = session.scalar(
            select(PdfFile.content).where(PdfFile.pdf_id == pdf_id, PdfFile.user_id == user_id)
        )
    if content is None:
        raise NOT_FOUND
    return content


def keep_place(session: Session, user_id: UUID, pdf_id: UUID, place: PlaceInput) -> None:
    pdf = get(session, user_id, pdf_id)
    pdf.page, pdf.pages = place.page, place.pages
    pdf.opened_at = func.now()
    session.commit()


def delete_pdf(session: Session, user_id: UUID, pdf_id: UUID) -> None:
    session.delete(get(session, user_id, pdf_id))
    session.commit()


def add_note(session: Session, user_id: UUID, pdf_id: UUID, data: NoteInput) -> PdfNote:
    pdf = get(session, user_id, pdf_id)
    if data.page > (pdf.pages or data.page):
        raise AppError(422, "no_such_page", "This PDF has no such page.")
    if len(pdf.notes) >= MOST_NOTES:
        raise AppError(409, "too_many_notes", "This PDF has 1,000 notes, the most it can have.")
    pdf_id = pdf.id  # counting saves the session, and then the PDF would be read again
    if not allow(session, PDF_NOTES, str(user_id)):
        raise AppError(429, "too_many_notes", "You’ve added 300 notes today. Try again tomorrow.")
    note = PdfNote(pdf_id=pdf_id, user_id=user_id, page=data.page, text=data.text)
    session.add(note)
    session.commit()
    return note


def change_note(session: Session, user_id: UUID, pdf_id: UUID, note_id: UUID, text: str) -> None:
    note = session.scalar(
        select(PdfNote).where(
            PdfNote.id == note_id, PdfNote.pdf_id == pdf_id, PdfNote.user_id == user_id
        )
    )
    if note is None:
        raise NOTE_NOT_FOUND
    note.text = text
    session.commit()


def delete_note(session: Session, user_id: UUID, pdf_id: UUID, note_id: UUID) -> None:
    """Deleting twice is fine: either way, the note is gone."""
    session.execute(delete(PdfNote).filter_by(id=note_id, pdf_id=pdf_id, user_id=user_id))
    session.commit()


def all_pdfs(session: Session, user_id: UUID) -> Sequence[Pdf]:
    """The one opened last comes first."""
    return session.scalars(
        select(Pdf).where(Pdf.user_id == user_id).order_by(Pdf.opened_at.desc(), Pdf.id.desc())
    ).all()
