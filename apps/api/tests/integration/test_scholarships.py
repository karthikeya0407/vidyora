"""The Scholarships page is for students who are logged in."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration


def test_reading_the_list(
    make_member: Callable[[str], TestClient], new_client: Callable[[], TestClient]
) -> None:
    answer = make_member("asha@example.com").get("/scholarships")
    assert answer.status_code == 200
    assert len(answer.json()["scholarships"]) == 25
    assert new_client().get("/scholarships").status_code == 401
