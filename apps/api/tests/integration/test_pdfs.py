"""PDFs: only real ones, within the limits, private, and with notes that last."""

from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from vidyora.modules.pdfs import service

pytestmark = pytest.mark.integration

MakeMember = Callable[[str], TestClient]
PDF = b"%PDF-1.7\n" + bytes(range(256))


@pytest.fixture
def asha(make_member: MakeMember) -> TestClient:
    return make_member("asha@example.com")


def upload(client: TestClient, content: bytes = PDF, name: str = "Biology.pdf") -> Any:
    return client.post("/pdfs", content=content, headers={"x-file-name": quote(name)})


def added(client: TestClient, **kwargs: Any) -> str:
    response = upload(client, **kwargs)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def test_a_pdf_comes_back_exactly_as_it_was(asha: TestClient) -> None:
    pdf_id = added(asha, name="जीव विज्ञान.pdf")
    shelf = asha.get("/pdfs").json()
    assert [(p["title"], p["page"], p["pages"]) for p in shelf["pdfs"]] == [("जीव विज्ञान", 1, None)]
    assert shelf["used"] == len(PDF)
    file = asha.get(f"/pdfs/{pdf_id}/file")
    assert file.content == PDF
    assert file.headers["content-type"] == "application/pdf"
    assert file.headers["content-disposition"] == "attachment"
    assert file.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    ("name", "title"),
    [
        ("C:\\books\\Notes.PDF", "Notes"),
        ("a\n\tb.pdf", "a b"),
        (".pdf", "Untitled"),
        ("", "Untitled"),
    ],
)
def test_titles_come_from_file_names(name: str, title: str) -> None:
    assert service.title_from(name) == title


def test_long_names_are_shortened(asha: TestClient) -> None:
    assert len(upload(asha, name="x" * 400 + ".pdf").json()["title"]) == 150


def test_only_pdfs_within_the_limits(asha: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    for wrong in [b"", b"<script>alert(1)</script>", b"PK\x03\x04"]:
        assert upload(asha, wrong).json()["code"] == "not_a_pdf"
    monkeypatch.setattr(service, "LARGEST_FILE", len(PDF))
    monkeypatch.setattr(service, "SPACE", 2 * len(PDF))
    too_large = upload(asha, PDF + b"x")
    assert (too_large.status_code, too_large.json()["code"]) == (413, "too_large")
    # Without a stated length, the size is still noticed while reading.
    parts = asha.post("/pdfs", content=iter([PDF, b"x"]))
    assert (parts.status_code, parts.json()["code"]) == (413, "too_large")
    first = added(asha)
    added(asha)
    assert upload(asha).json()["code"] == "no_space"
    assert asha.post(f"/pdfs/{first}/delete").status_code == 204
    added(asha)


def test_the_place_is_kept_and_the_last_opened_comes_first(asha: TestClient) -> None:
    first, second = added(asha, name="1.pdf"), added(asha, name="2.pdf")
    place = f"/pdfs/{first}/place"
    assert asha.put(place, json={"page": 7, "pages": 12}).status_code == 204
    assert [p["id"] for p in asha.get("/pdfs").json()["pdfs"]] == [first, second]
    pdf = asha.get(f"/pdfs/{first}").json()
    assert (pdf["page"], pdf["pages"]) == (7, 12)
    for wrong in [{"page": 13, "pages": 12}, {"page": 0, "pages": 12}, {"page": 1}]:
        assert asha.put(place, json=wrong).status_code == 422


def test_notes_are_written_changed_and_deleted(asha: TestClient) -> None:
    pdf_id = added(asha)
    asha.put(f"/pdfs/{pdf_id}/place", json={"page": 1, "pages": 9})
    notes = f"/pdfs/{pdf_id}/notes"
    later = asha.post(notes, json={"page": 9, "text": "  Learn this\nby heart "}).json()
    early = asha.post(notes, json={"page": 2, "text": "Cells"}).json()
    assert later["text"] == "Learn this\nby heart"
    assert [n["id"] for n in asha.get(f"/pdfs/{pdf_id}").json()["notes"]] == [
        early["id"],
        later["id"],
    ]
    assert asha.post(notes, json={"page": 10, "text": "x"}).json()["code"] == "no_such_page"
    for wrong in ["", "   ", "\x00", "x" * 5001]:
        assert asha.post(notes, json={"page": 1, "text": wrong}).status_code == 422
    assert asha.put(f"{notes}/{early['id']}", json={"text": "Tissues"}).status_code == 204
    exported = asha.get("/privacy/export").json()["pdfs"]
    assert [note["text"] for note in exported[0]["notes"]] == ["Tissues", "Learn this\nby heart"]
    assert [asha.post(f"{notes}/{early['id']}/delete").status_code for _ in "12"] == [204, 204]
    assert asha.put(f"{notes}/{early['id']}", json={"text": "x"}).status_code == 404
    assert len(asha.get(f"/pdfs/{pdf_id}").json()["notes"]) == 1


def test_nobody_else_can_reach_a_pdf(
    asha: TestClient, make_member: MakeMember, new_client: Callable[[], TestClient]
) -> None:
    pdf_id = added(asha)
    note = asha.post(f"/pdfs/{pdf_id}/notes", json={"page": 1, "text": "Mine"}).json()["id"]
    ravi = make_member("ravi@example.com")
    base = f"/pdfs/{pdf_id}"
    assert ravi.get("/pdfs").json()["pdfs"] == []
    assert ravi.get(base).status_code == 404
    assert ravi.get(f"{base}/file").status_code == 404
    assert ravi.put(f"{base}/place", json={"page": 1, "pages": 1}).status_code == 404
    assert ravi.post(f"{base}/notes", json={"page": 1, "text": "x"}).status_code == 404
    assert ravi.put(f"{base}/notes/{note}", json={"text": "x"}).status_code == 404
    ravi.post(f"{base}/notes/{note}/delete")
    assert ravi.post(f"{base}/delete").status_code == 404
    assert [n["text"] for n in asha.get(base).json()["notes"]] == ["Mine"]
    visitor = new_client()
    assert visitor.get(f"{base}/file").status_code == 401
    assert upload(visitor).status_code == 401


def test_deleting_leaves_nothing_behind(asha: TestClient, engine: Engine) -> None:
    kept, gone = added(asha), added(asha)
    for pdf_id in [kept, gone]:
        asha.post(f"/pdfs/{pdf_id}/notes", json={"page": 1, "text": "x"})

    def rows() -> list[int]:
        with engine.connect() as connection:
            return [
                connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()
                for table in ["pdfs", "pdf_files", "pdf_notes"]
            ]

    asha.post(f"/pdfs/{gone}/delete")
    assert rows() == [1, 1, 1]
    asha.post("/privacy/delete-account", json={"password": "maple river candle"})
    assert rows() == [0, 0, 0]
