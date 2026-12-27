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


def test_saving_is_private_and_can_be_undone(make_member: Callable[[str], TestClient]) -> None:
    asha, ravi = make_member("asha@example.com"), make_member("ravi@example.com")

    def saved(client: TestClient) -> list[str]:
        found = client.get("/scholarships").json()["scholarships"]
        return [one["id"] for one in found if one["saved"]]

    one = asha.get("/scholarships").json()["scholarships"][0]["id"]
    for _ in range(2):  # a second press changes nothing
        assert asha.put(f"/scholarships/{one}/saved", json={"saved": True}).status_code == 204
    assert saved(asha) == [one]
    assert saved(ravi) == []
    (record,) = asha.get("/privacy/export").json()["saved_scholarships"]
    assert record["scholarship"] == one

    ravi.put(f"/scholarships/{one}/saved", json={"saved": False})
    assert saved(asha) == [one]
    asha.put(f"/scholarships/{one}/saved", json={"saved": False})
    assert saved(asha) == []
    assert asha.put("/scholarships/not-real/saved", json={"saved": True}).status_code == 404
