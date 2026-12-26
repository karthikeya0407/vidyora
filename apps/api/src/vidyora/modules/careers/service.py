"""Finds careers."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from vidyora.core.errors import AppError
from vidyora.modules.careers.models import Career, CareerFact


def search(session: Session, query: str) -> Sequence[Career]:
    """Every word must appear in the career's name, its other names or its field."""
    names = func.concat_ws(
        " ", Career.title, func.array_to_string(Career.other_names, " "), Career.field
    )
    words = [names.icontains(word, autoescape=True) for word in query.split()]
    return session.scalars(select(Career).where(*words).order_by(Career.field, Career.title)).all()


def find_by_name(session: Session, name: str) -> Career | None:
    """The career a student means, if they typed its name or one of its other names."""
    wanted = " ".join(name.lower().split())
    for career in search(session, name):
        if wanted in [known.lower() for known in [career.title, *career.other_names]]:
            return career
    return None


def get(session: Session, slug: str) -> Career:
    career = session.get(
        Career, slug, options=[selectinload(Career.facts).joinedload(CareerFact.source)]
    )
    if career is None:
        raise AppError(404, "career_not_found", "We don't have this career yet.")
    return career
