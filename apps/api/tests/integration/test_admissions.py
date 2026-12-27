"""The guides know the student's own goal, and need a login."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers

pytestmark = pytest.mark.integration


def test_the_guides_follow_the_student(
    make_member: Callable[[str], TestClient],
    new_client: Callable[[], TestClient],
    engine: Engine,
) -> None:
    with Session(engine) as session:
        load_careers(session)
    asha, ravi = make_member("asha@example.com"), make_member("ravi@example.com")
    assert asha.post("/careers/doctor/goal").status_code < 300
    found = asha.get("/admissions").json()
    assert (found["goal"], found["career"], len(found["guides"])) == ("Doctor", "doctor", 8)
    other = ravi.get("/admissions").json()
    assert (other["goal"], other["career"]) == (None, None)

    assert new_client().get("/admissions").status_code == 401
