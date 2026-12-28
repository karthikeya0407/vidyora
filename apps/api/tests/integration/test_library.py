"""Study resources: they fit real steps, can be found, and saved ones stay private."""

import json
import re
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from vidyora.modules.careers.load import load_careers
from vidyora.modules.library import load
from vidyora.modules.library.load import load_resources

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]


@pytest.fixture
def asha(make_member: MakeMember, engine: Engine) -> TestClient:
    with Session(engine) as session:
        load_careers(session)
        load_resources(session)
    return make_member("asha@example.com")


def find(client: TestClient, **wanted: Any) -> list[Any]:
    response = client.get("/library", params=wanted)
    assert response.status_code == 200, response.text
    found: list[Any] = response.json()
    return found


def ids(client: TestClient, **wanted: Any) -> list[str]:
    return [resource["id"] for resource in find(client, **wanted)]


def save(client: TestClient, resource_id: str, saved: bool = True) -> int:
    return client.put(f"/library/{resource_id}/saved", json={"saved": saved}).status_code


def test_the_file_is_loaded_whole_and_helps_every_career(asha: TestClient) -> None:
    everything = find(asha)
    assert len(everything) == len(json.loads(load.FILE.read_text(encoding="utf-8")))
    assert len({resource["url"] for resource in everything}) == len(everything)
    assert all(resource["url"].startswith("https://") for resource in everything)
    for career in asha.get("/careers").json():
        assert find(asha, career=career["slug"]), career["slug"]


def test_searching_and_filtering(asha: TestClient) -> None:
    assert ids(asha, q="  neet mock ") == ["sathee-neet"]
    assert ids(asha, q="harvard", kind="course") == ["cs50"]
    assert ids(asha, q="harvard", kind="lab") == []
    assert ids(asha, q="%") == []
    assert {resource["kind"] for resource in find(asha, kind="syllabus")} == {"syllabus"}
    for resource in find(asha, career="cook"):
        assert any(step.startswith("cook/") for step in resource["steps"])
    assert ids(asha, career="unknown") == []
    for bad in [{"kind": "film"}, {"career": "a/b"}, {"q": "\x00"}, {"q": "x" * 101}]:
        assert asha.get("/library", params=bad).status_code == 422


def test_every_career_has_a_video_that_the_website_can_play(asha: TestClient) -> None:
    for career in asha.get("/careers").json():
        assert find(asha, career=career["slug"], kind="video"), career["slug"]
    for video in find(asha, kind="video"):
        assert re.fullmatch(
            r"https://www\.youtube\.com/(watch\?v=[\w-]{11}|playlist\?list=PL[\w-]{10,40})",
            video["url"],
        ), video["id"]


def test_one_resource_can_be_opened(asha: TestClient, new_client: Callable[[], TestClient]) -> None:
    save(asha, "video-python")
    video = asha.get("/library/video-python").json()
    assert (video["kind"], video["saved"]) == ("video", True)
    assert asha.get("/library/video-excel").json()["saved"] is False
    assert asha.get("/library/unknown").status_code == 404
    assert new_client().get("/library/video-python").status_code == 401


def test_saving_and_removing(asha: TestClient) -> None:
    assert ids(asha, saved=True) == []
    assert [save(asha, "cs50"), save(asha, "cs50"), save(asha, "nptel")] == [204] * 3
    assert ids(asha, saved=True) == ["cs50", "nptel"]
    assert [r["id"] for r in find(asha) if r["saved"]] == ["cs50", "nptel"]
    records = asha.get("/privacy/export").json()["saved_resources"]
    assert [record["resource"] for record in records] == ["cs50", "nptel"]
    assert save(asha, "cs50", saved=False) == 204
    assert ids(asha, saved=True) == ["nptel"]
    assert save(asha, "unknown") == 404


def test_saved_resources_are_private(
    asha: TestClient, make_member: MakeMember, new_client: Callable[[], TestClient]
) -> None:
    save(asha, "cs50")
    ravi = make_member("ravi@example.com")
    assert ids(ravi, saved=True) == []
    save(ravi, "cs50", saved=False)
    assert ids(asha, saved=True) == ["cs50"]
    visitor = new_client()
    assert visitor.get("/library").status_code == 401
    assert save(visitor, "cs50") == 401


def test_the_backend_cannot_change_the_library(asha: TestClient, app_engine: Engine) -> None:
    with pytest.raises(DBAPIError, match="permission denied"), app_engine.begin() as connection:
        connection.execute(text("UPDATE resources SET url = 'https://evil.example'"))


def test_loading_again_keeps_saved_ones_and_refuses_unknown_steps(
    asha: TestClient, engine: Engine, monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    save(asha, "cs50")
    save(asha, "nptel")
    data = json.loads(load.FILE.read_text(encoding="utf-8"))
    file = tmp_path / "resources.json"
    monkeypatch.setattr(load, "FILE", file)
    file.write_text(json.dumps([r for r in data if r["id"] != "nptel"]), encoding="utf-8")
    with Session(engine) as session:
        load_resources(session)
    assert ids(asha, saved=True) == ["cs50"]
    file.write_text(json.dumps([data[0] | {"steps": ["doctor/unknown"]}]), encoding="utf-8")
    with Session(engine) as session, pytest.raises(ValueError, match="doctor/unknown"):
        load_resources(session)
