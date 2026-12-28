"""Shapes of the Skill Passport."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from vidyora.modules.practice.schemas import TopicOutput
from vidyora.modules.profiles.schemas import Skill
from vidyora.modules.skills.rules import Level


class ResultOutput(BaseModel):
    """What one finished test says about one skill."""

    test: UUID
    name: str
    finished_at: datetime
    right: int
    asked: int


class NextOutput(BaseModel):
    title: str
    link: str


class SkillOutput(BaseModel):
    id: str
    name: str
    level: Level | None
    # From the last few tests, like the topics.
    right: int
    asked: int
    still_needed: int  # answers until there is a level
    exam: str | None  # the exam of the student's goal that tests this skill
    topics: list[TopicOutput]  # only those with answers
    results: list[ResultOutput]  # the newest comes first
    first: ResultOutput | None  # the oldest one, if it is not among the results
    next: NextOutput


class PieceOutput(BaseModel):
    id: UUID
    title: str
    handed_in_at: datetime
    words: int
    asked_words: tuple[int, int]


class WritingOutput(BaseModel):
    id: str
    name: str
    for_goal: bool
    pieces: list[PieceOutput]


class ProjectDone(BaseModel):
    id: str
    title: str
    practised: list[str]
    finished_at: datetime


class StepDone(BaseModel):
    heading: str
    done_at: datetime


class CareerSteps(BaseModel):
    slug: str
    title: str
    steps: list[StepDone]


class PassportOutput(BaseModel):
    enough_answers: int
    skills: list[SkillOutput]
    writing: list[WritingOutput]
    projects: list[ProjectDone]  # the newest comes first
    careers: list[CareerSteps]
    told_us: list[Skill]
