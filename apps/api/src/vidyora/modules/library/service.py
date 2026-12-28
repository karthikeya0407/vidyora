"""Finds study resources and remembers which ones a student saved."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.library.models import Resource, SavedResource
from vidyora.modules.library.schemas import ResourceOutput, Wanted

NOT_FOUND = AppError(404, "resource_not_found", "This resource is no longer in the library.")


def find(session: Session, user_id: UUID, wanted: Wanted) -> list[ResourceOutput]:
    """Every word must appear in the title, publisher, description or subjects."""
    text = func.concat_ws(
        " ",
        Resource.title,
        Resource.publisher,
        Resource.about,
        func.array_to_string(Resource.subjects, " "),
    )
    query = select(Resource).order_by(Resource.position)
    query = query.where(*[text.icontains(word, autoescape=True) for word in wanted.q.split()])
    if wanted.kind:
        query = query.where(Resource.kind == wanted.kind)
    if wanted.career:
        steps = func.array_to_string(Resource.steps, " ")
        query = query.where(func.concat(" ", steps).contains(f" {wanted.career}/"))
    saved = {row.resource_id for row in all_saved(session, user_id)}
    if wanted.saved:
        query = query.where(Resource.id.in_(saved))
    return [
        ResourceOutput.model_validate(resource).model_copy(update={"saved": resource.id in saved})
        for resource in session.scalars(query)
    ]


def get(session: Session, user_id: UUID, resource_id: str) -> ResourceOutput:
    resource = session.get(Resource, resource_id)
    if resource is None:
        raise NOT_FOUND
    saved = session.get(SavedResource, (user_id, resource_id)) is not None
    return ResourceOutput.model_validate(resource).model_copy(update={"saved": saved})


def save(session: Session, user_id: UUID, resource_id: str, saved: bool) -> None:
    if session.get(Resource, resource_id) is None:
        raise NOT_FOUND
    row = {"user_id": user_id, "resource_id": resource_id}
    if saved:
        session.execute(insert(SavedResource).values(**row).on_conflict_do_nothing())
    else:
        session.execute(delete(SavedResource).filter_by(**row))
    session.commit()


def all_saved(session: Session, user_id: UUID) -> Sequence[SavedResource]:
    return session.scalars(
        select(SavedResource)
        .where(SavedResource.user_id == user_id)
        .order_by(SavedResource.saved_at, SavedResource.resource_id)
    ).all()
