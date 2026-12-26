"""Shapes of the onboarding answers. Every question is optional."""

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, Field, StringConstraints, model_validator

LIST_LIMIT = 15
NO_CONTROL_CHARACTERS = r"^[^\x00-\x1f\x7f<>]*$"


def _empty_to_none(value: str | None) -> str | None:
    return value or None


Text = Annotated[
    str, StringConstraints(strip_whitespace=True, max_length=100, pattern=NO_CONTROL_CHARACTERS)
]
OptionalText = Annotated[Text | None, AfterValidator(_empty_to_none)]
Label = Annotated[Text, StringConstraints(min_length=1)]


def sorted_set[T: (int, str)](values: list[T]) -> list[T]:
    return sorted(set(values))


def _unique(labels: list[str]) -> list[str]:
    """Drops repeats such as "Maths" and "maths", keeping the first."""
    return list({label.lower(): label for label in reversed(labels)}.values())[::-1]


Labels = Annotated[list[Label], Field(max_length=LIST_LIMIT), AfterValidator(_unique)]

EducationLevel = Literal[
    "secondary",
    "upper_secondary",
    "vocational",
    "undergraduate",
    "postgraduate",
    "doctorate",
    "not_studying",
    "other",
]
SkillLevel = Literal["beginner", "comfortable", "confident"]
LearningStyle = Literal["videos", "reading", "practice", "projects", "discussion"]
Step = Literal["place", "studies", "goal", "skills", "learning", "time"]
STEPS: tuple[Step, ...] = ("place", "studies", "goal", "skills", "learning", "time")


class PlaceAnswers(BaseModel):
    country_code: Annotated[str, Field(pattern=r"^[A-Z]{2}$")] | None = None
    region: OptionalText = None
    city: OptionalText = None


class StudiesAnswers(BaseModel):
    education_level: EducationLevel | None = None
    education_detail: OptionalText = None
    stream: OptionalText = None
    subjects: Labels = []


class GoalAnswers(BaseModel):
    goal: OptionalText = None
    goal_undecided: bool = False
    goal_reason: Annotated[
        Annotated[
            str,
            StringConstraints(
                strip_whitespace=True, max_length=300, pattern=r"^[^\x00-\x09\x0b-\x1f\x7f<>]*$"
            ),
        ]
        | None,
        AfterValidator(_empty_to_none),
    ] = None
    goal_knowledge: Literal["new", "some", "a_lot"] | None = None
    other_goals: Labels = []
    interests: Labels = []

    @model_validator(mode="after")
    def undecided_means_no_main_goal(self) -> Self:
        if self.goal_undecided:
            self.goal = self.goal_reason = self.goal_knowledge = None
        if self.goal:
            main = self.goal.lower()
            self.other_goals = [title for title in self.other_goals if title.lower() != main]
        return self


class Skill(BaseModel):
    label: Label
    level: SkillLevel = "beginner"


def _unique_skills(skills: list[Skill]) -> list[Skill]:
    return list({skill.label.lower(): skill for skill in reversed(skills)}.values())[::-1]


class SkillsAnswers(BaseModel):
    skills: Annotated[
        list[Skill], Field(max_length=LIST_LIMIT), AfterValidator(_unique_skills)
    ] = []
    strengths: Labels = []
    difficulties: Labels = []


class LearningAnswers(BaseModel):
    language: OptionalText = None
    learning_styles: Annotated[
        list[LearningStyle], Field(max_length=5), AfterValidator(sorted_set)
    ] = []
    budget: Literal["free_only", "low_cost", "flexible"] | None = None


class TimeAnswers(BaseModel):
    study_days: Annotated[
        list[Annotated[int, Field(ge=1, le=7)]], Field(max_length=7), AfterValidator(sorted_set)
    ] = []
    daily_minutes: Annotated[int, Field(ge=5, le=960)] | None = None
    study_time: Literal["morning", "afternoon", "evening", "night", "varies"] | None = None


class SkipInput(BaseModel):
    step: Step


class ProfileOutput(BaseModel):
    """Everything the student told us, grouped by question."""

    next_step: Step | None
    place: PlaceAnswers
    studies: StudiesAnswers
    goal: GoalAnswers
    skills: SkillsAnswers
    learning: LearningAnswers
    time: TimeAnswers
