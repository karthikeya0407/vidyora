"""Shape of a resume. Every part is optional, and empty parts are left out of the finished page.

We never ask for a date of birth, a photo, religion, caste, family or an identity number.
"""

import re
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field, StringConstraints

ENTRY_LIMIT = 6


def _clean(value: object) -> object:
    """Words copied from another program can carry invisible characters. Only new lines stay."""
    if not isinstance(value, str):
        return value
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f]", " ", value.replace("\r\n", "\n"))


def _one_line(value: object) -> object:
    return re.sub(r"\s+", " ", value) if isinstance(value, str) else value


# The page's boxes have the same limits. See apps/web/src/features/resume/resume.ts
Line = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=120),
    BeforeValidator(_one_line),
    BeforeValidator(_clean),
]
Lines = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=600), BeforeValidator(_clean)
]


class Entry(BaseModel):
    """One course, job or project."""

    what: Line = ""
    where: Line = ""
    when: Line = ""
    details: Lines = ""


Entries = Annotated[list[Entry], Field(max_length=ENTRY_LIMIT)]


class Resume(BaseModel):
    name: Line = ""
    headline: Line = ""
    phone: Line = ""
    email: Line = ""
    city: Line = ""
    link: Line = ""
    about: Lines = ""
    education: Entries = []
    experience: Entries = []
    projects: Entries = []
    skills: Lines = ""
    languages: Lines = ""
    achievements: Lines = ""


class ResumeOutput(BaseModel):
    resume: Resume
    # False while it only shows what the student told us elsewhere. Nothing is stored yet.
    saved: bool
