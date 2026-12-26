"""Copies resources.json into the database. Runs each time the database is prepared."""

import json
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from vidyora.modules.careers.models import CareerFact
from vidyora.modules.library.models import Resource

FILE = Path(__file__).with_name("resources.json")


def load_resources(session: Session) -> None:
    """The file is the truth: anything removed from it also leaves the database."""
    data: list[dict[str, Any]] = json.loads(FILE.read_text(encoding="utf-8"))
    facts = session.execute(select(CareerFact.career_slug, CareerFact.key))
    known = {f"{slug}/{key}" for slug, key in facts}
    for position, resource in enumerate(data):
        if unknown := set(resource["steps"]) - known:
            raise ValueError(f"{resource['id']} names steps that do not exist: {unknown}")
        checked_on = date.fromisoformat(resource["checked_on"])
        session.merge(Resource(**resource | {"position": position, "checked_on": checked_on}))
    session.flush()
    session.execute(delete(Resource).where(Resource.id.not_in([r["id"] for r in data])))
    session.commit()
