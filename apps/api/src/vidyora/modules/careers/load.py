"""Copies careers.json into the database. Runs each time the database is prepared."""

import json
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from vidyora.modules.careers.models import Career, CareerFact, Source

FILE = Path(__file__).with_name("careers.json")


def load_careers(session: Session) -> None:
    """The file is the truth: anything removed from it also leaves the database."""
    data: dict[str, Any] = json.loads(FILE.read_text(encoding="utf-8"))
    session.execute(delete(CareerFact))
    for source in data["sources"]:
        checked_on = date.fromisoformat(source["checked_on"])
        session.merge(Source(**source | {"checked_on": checked_on}))
    for career in data["careers"]:
        facts = career.pop("facts")
        session.merge(Career(**career))
        session.flush()
        session.add_all(
            CareerFact(career_slug=career["slug"], position=position, **fact)
            for position, fact in enumerate(facts)
        )
    session.flush()
    slugs = [career["slug"] for career in data["careers"]]
    session.execute(delete(Career).where(Career.slug.not_in(slugs)))
    session.execute(delete(Source).where(Source.id.not_in([s["id"] for s in data["sources"]])))
    session.commit()
