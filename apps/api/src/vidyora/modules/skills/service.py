"""Puts the proof together. Nothing is stored: deleting the work also removes its proof."""

from collections import defaultdict
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from vidyora.modules.assignments.service import all_writings
from vidyora.modules.assignments.tasks import kinds
from vidyora.modules.careers.models import Career
from vidyora.modules.planner.ideas import WRITING_IN
from vidyora.modules.practice import service as practice
from vidyora.modules.practice.exams import EXAMS
from vidyora.modules.practice.models import PracticeTest
from vidyora.modules.practice.schemas import SubjectOutput
from vidyora.modules.profiles.service import get_profile
from vidyora.modules.projects.service import all_projects, all_works
from vidyora.modules.roadmaps.service import all_progress, get_roadmap
from vidyora.modules.skills.rules import ENOUGH_ANSWERS, level_of
from vidyora.modules.skills.schemas import (
    CareerSteps,
    NextOutput,
    PassportOutput,
    PieceOutput,
    ProjectDone,
    ResultOutput,
    SkillOutput,
    StepDone,
    WritingOutput,
)

MOST_SHOWN = 5


def get_passport(session: Session, user_id: UUID) -> PassportOutput:
    career = get_roadmap(session, user_id).career
    slug = career.slug if career else None
    return PassportOutput(
        enough_answers=ENOUGH_ANSWERS,
        skills=_skills(session, user_id, slug),
        writing=_writing(session, user_id, slug),
        projects=_projects(session, user_id),
        careers=_careers(session, user_id),
        told_us=get_profile(session, user_id).skills.skills,
    )


def _skills(session: Session, user_id: UUID, slug: str | None) -> list[SkillOutput]:
    """Skills for the exam of the student's goal come first."""
    exams = {
        part.subject: exam.name
        for exam in EXAMS.values()
        if exam.career == slug
        for part in exam.parts
    }
    results: defaultdict[str, list[ResultOutput]] = defaultdict(list)
    for test in practice.all_tests(session, user_id):
        if test.finished_at:
            for subject, (right, asked) in practice.by_subject(test).items():
                results[subject].append(
                    ResultOutput(
                        test=test.id,
                        name=_name(test),
                        finished_at=test.finished_at,
                        right=right,
                        asked=asked,
                    )
                )
    found = [
        _skill(subject, results[subject.id], exams.get(subject.id))
        for subject in practice.get_home(session, user_id).subjects
    ]
    return sorted(found, key=lambda one: one.exam is None)


def _skill(subject: SubjectOutput, results: list[ResultOutput], exam: str | None) -> SkillOutput:
    recent = results[: practice.RECENT_TESTS]
    right, asked = sum(one.right for one in recent), sum(one.asked for one in recent)
    return SkillOutput(
        id=subject.id,
        name=subject.name,
        level=level_of(right, asked),
        right=right,
        asked=asked,
        still_needed=max(0, ENOUGH_ANSWERS - asked),
        exam=exam,
        topics=[topic for topic in subject.topics if topic.asked],
        results=results[:MOST_SHOWN],
        first=results[-1] if len(results) > MOST_SHOWN else None,
        next=_next(subject, results),
    )


def _next(subject: SubjectOutput, results: list[ResultOutput]) -> NextOutput:
    weak = [topic for topic in subject.topics if topic.weak]
    if weak:
        topic = min(weak, key=lambda one: one.right / one.asked)
        return NextOutput(title=f"Go over again: {topic.name}", link=f"/practice/{results[0].test}")
    return NextOutput(title="Take a short test", link=f"/practice#{subject.id}")


def _name(test: PracticeTest) -> str:
    return EXAMS[test.subject].name if test.parts else "Short test"


def _writing(session: Session, user_id: UUID, slug: str | None) -> list[WritingOutput]:
    writings = [one for one in all_writings(session, user_id) if one.handed_in_at]
    found = []
    for kind in kinds():
        known = {task.id: task for task in kind.tasks}
        pieces = [
            PieceOutput(
                id=one.id,
                title=known[one.task].title,
                handed_in_at=one.handed_in_at,
                words=len(one.text.split()),
                asked_words=known[one.task].words,
            )
            for one in writings
            if one.handed_in_at and one.task in known
        ]
        for_goal = kind.id in WRITING_IN.get(slug or "", ())
        if pieces or for_goal:
            found.append(
                WritingOutput(id=kind.id, name=kind.name, for_goal=for_goal, pieces=pieces)
            )
    return sorted(found, key=lambda one: not one.for_goal)


def _projects(session: Session, user_id: UUID) -> list[ProjectDone]:
    known = all_projects()
    found = [
        ProjectDone(
            id=work.project_id,
            title=known[work.project_id].title,
            practised=known[work.project_id].learn,
            finished_at=work.finished_at,
        )
        for work in all_works(session, user_id)
        if work.finished_at and work.project_id in known
    ]
    return sorted(found, key=lambda one: one.finished_at, reverse=True)


def _careers(session: Session, user_id: UUID) -> list[CareerSteps]:
    """Steps we have since removed from a career are left out."""
    done = {
        (row.career_slug, row.step_key): row.changed_at
        for row in all_progress(session, user_id)
        if row.status == "done"
    }
    careers = session.scalars(
        select(Career)
        .where(Career.slug.in_({slug for slug, _ in done}))
        .options(selectinload(Career.facts))
        .order_by(Career.title)
    )
    found = []
    for career in careers:
        steps = [
            StepDone(heading=fact.heading, done_at=done[career.slug, fact.key])
            for fact in career.facts
            if (career.slug, fact.key) in done
        ]
        if steps:
            found.append(CareerSteps(slug=career.slug, title=career.title, steps=steps))
    return found
