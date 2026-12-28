"""Small typing mistakes are fixed, and real words are left alone."""

import pytest

from vidyora.modules.jobs.spelling import correct, words_in

KNOWN = words_in(["AI Engineer", "Doctor", "Civil servant (IAS)", "Teachers", "Data Scientist"])


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("ai enginner", "ai engineer"),
        ("Docter", "doctor"),
        ("civil servent", "civil servant"),
        ("data sceintist", "data scientist"),
        ("teach", None),  # the start of a known word
        ("isa", None),  # too short to guess
        ("wizard", None),
        ("engineer", None),
        ("((((", None),
        ("", None),
    ],
)
def test_correcting(typed: str, expected: str | None) -> None:
    assert correct(typed, KNOWN) == expected
