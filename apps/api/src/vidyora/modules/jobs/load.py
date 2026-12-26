"""Copies jobs.json into the database. Runs each time the database is prepared."""

import json
from pathlib import Path
from typing import Any

from sqlalchemy import delete, insert
from sqlalchemy.orm import Session

from vidyora.modules.jobs.models import Job

FILE = Path(__file__).with_name("jobs.json")


def load_jobs(session: Session) -> None:
    """The file is the truth. Nothing points at a job, so they can all be replaced."""
    jobs: list[dict[str, Any]] = json.loads(FILE.read_text(encoding="utf-8"))
    session.execute(delete(Job))
    session.execute(insert(Job), jobs)
    session.commit()
