"""Finds what a student could do next, from everything VIDYORA knows about their studies."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from vidyora.modules.assignments.service import all_writings
from vidyora.modules.assignments.tasks import kinds, tasks
from vidyora.modules.library.schemas import ResourceOutput, Wanted
from vidyora.modules.library.service import find
from vidyora.modules.pdfs.service import all_pdfs
from vidyora.modules.planner.models import PlanTask
from vidyora.modules.planner.rules import LONGEST, SHORTEST, Idea
from vidyora.modules.practice import service as practice
from vidyora.modules.practice.exams import EXAMS
from vidyora.modules.practice.models import PracticeTest
from vidyora.modules.projects.service import all_projects, all_works, steps_done
from vidyora.modules.roadmaps.schemas import RoadmapOutput

A_WEEK = timedelta(days=6)
STILL_FRESH = timedelta(days=14)
MOST_WEAK_TOPICS = 2
TESTS_BEFORE_AN_EXAM = 3
BETWEEN_PROJECT_DAYS = timedelta(days=2)

# The written tasks that each exam asks for. The sources are named in tasks.json.
WRITING_IN = {
    "bank-officer": ("essay", "reading"),
    "sbi-officer": ("email", "situation", "report", "precis"),
    "ias-officer": ("essay", "precis", "reading"),
    "ips-officer": ("essay", "precis", "reading"),
}
KINDS_FOR = {
    "videos": ("video", "course"),
    "reading": ("textbook", "guide"),
    "practice": ("practice",),
    "projects": ("lab",),
}
WHAT_TO_DO = {
    "textbook": "Read",
    "course": "Study a lesson",
    "practice": "Practise",
    "syllabus": "Read the syllabus",
    "lab": "Try an experiment",
    "guide": "Read",
    "video": "Watch",
}

READING = (WHAT_TO_DO["textbook"], "Read on")


@dataclass
class Ideas:
    practice: list[Idea] = field(default_factory=list)
    study: list[Idea] = field(default_factory=list)
    exam: Idea | None = None


def find_ideas(
    session: Session,
    user_id: UUID,
    today: date,
    roadmap: RoadmapOutput,
    styles: Sequence[str],
    past: Sequence[PlanTask],
    first: str | None = None,
    exam_is_near: bool = False,
) -> Ideas:
    """ "past" holds the tasks of earlier days. The most important ideas come first."""
    slug = roadmap.career.slug if roadmap.career else None
    done = {task.ref: task for task in sorted(past, key=lambda one: one.day) if task.done_at}
    this_week = [task.ref for task in past if task.day >= today - A_WEEK]
    ideas = Ideas()
    if slug is None and "explore" not in this_week:
        ideas.practice.append(
            Idea(
                "explore",
                "Look at two careers",
                "Choose one as your goal, and your plan will follow its roadmap.",
                "/careers",
            )
        )
    exam_subjects = _add_tests(ideas, session, user_id, slug, done, this_week)
    _add_writing(ideas, session, user_id, slug, this_week)
    ideas.practice += exam_subjects  # weak topics and the weekly writing are worth more
    if slug:
        _add_study(ideas, session, user_id, roadmap, slug, styles, done)
    _add_pdf(ideas, session, user_id)
    ideas.study.sort(key=lambda idea: done[idea.ref].day if idea.ref in done else date.min)
    if first == "reading":
        ideas.study.sort(key=lambda idea: not idea.title.startswith(READING))
    elif exam_is_near and first is None:
        ideas.study.sort(key=lambda idea: not idea.title.startswith(WHAT_TO_DO["practice"]))
    if not exam_is_near:
        _add_project(ideas, session, user_id, today, past, 1 if first == "reading" else 0)
    return ideas


def _add_project(
    ideas: Ideas,
    session: Session,
    user_id: UUID,
    today: date,
    past: Sequence[PlanTask],
    place: int,
) -> None:
    """One project at a time, at most every third day. A forgotten one is not brought up again."""
    lately = today - BETWEEN_PROJECT_DAYS
    if any(task.ref.startswith("project:") and task.day >= lately for task in past):
        return
    recently = datetime.now(UTC) - STILL_FRESH
    open_works = [
        work
        for work in all_works(session, user_id)
        if work.finished_at is None
        and work.changed_at > recently
        and work.project_id in all_projects()
    ]
    if not open_works:
        return
    work = max(open_works, key=lambda one: one.changed_at)
    project = all_projects()[work.project_id]
    done = steps_done(project, work.steps)
    step = next((step.title for step in project.steps if step.key not in done), None)
    ideas.study.insert(
        place,
        Idea(
            f"project:{project.id}",
            f"Your project: {project.title}",
            f"Next step: {step}." if step else "Every step is done. Write what you made.",
            f"/practice/projects/{project.id}",
            LONGEST if step else SHORTEST,
        ),
    )


def _add_writing(
    ideas: Ideas, session: Session, user_id: UUID, slug: str | None, this_week: list[str]
) -> None:
    writings = all_writings(session, user_id)
    known = {task.id: task for _, task in tasks().values()}
    recently = datetime.now(UTC) - STILL_FRESH
    for one in writings:
        if one.handed_in_at is None and one.changed_at > recently and one.task in known:
            ideas.practice.insert(
                0,
                Idea(
                    f"draft:{one.task}",
                    f"Finish your writing: {known[one.task].title}",
                    "Your draft is saved. Check it against the list, then hand it in.",
                    f"/practice/assignments/{one.task}",
                ),
            )
            return
    if any(ref.startswith(("writing:", "draft:")) for ref in this_week):
        return
    times = [one.task for one in writings]
    wanted = [
        (times.count(task.id), kind, task)
        for kind in kinds()
        if kind.id in WRITING_IN.get(slug or "", ())
        for task in kind.tasks
    ]
    if wanted:
        _, kind, task = min(wanted, key=lambda one: one[0])
        ideas.practice.append(
            Idea(
                f"writing:{task.id}",
                f"Write: {task.title}",
                f"{kind.name}. {kind.used_in}",
                f"/practice/assignments/{task.id}",
                task.minutes,
            )
        )


def _add_tests(
    ideas: Ideas,
    session: Session,
    user_id: UUID,
    slug: str | None,
    done: dict[str, PlanTask],
    this_week: list[str],
) -> list[Idea]:
    """Gives back the tests that matter least, so that the caller can put them last."""
    home = practice.get_home(session, user_id)
    if home.open:
        ideas.practice.insert(
            0,
            Idea(
                f"open-test:{home.open.id}",
                f"Finish your test: {home.open.subject}",
                "It is still open. Finish it to see every answer explained.",
                f"/practice/{home.open.id}",
            ),
        )
    finished = [test for test in practice.all_tests(session, user_id) if test.finished_at]
    latest: dict[str, PracticeTest] = {}
    for test in finished:  # the newest comes first
        for name in [part["subject"] for part in test.parts or []] or [test.subject]:
            latest.setdefault(name, test)

    names = {subject.id: subject.name for subject in home.subjects}
    weakest = sorted(
        (
            (topic.right / topic.asked, subject.id, topic)
            for subject in home.subjects
            for topic in subject.topics
            if topic.weak
        ),
        key=lambda one: one[0],
    )
    weak_subjects: list[str] = []
    for _, subject, topic in weakest:
        if subject in weak_subjects or len(weak_subjects) == MOST_WEAK_TOPICS:
            continue
        weak_subjects.append(subject)
        test, ref = latest[subject], f"topic:{subject}/{topic.name}"
        studied = done[ref].done_at if ref in done else None
        if studied and test.finished_at and studied > test.finished_at:
            ideas.practice.append(
                _short_test(subject, names[subject], f"See if {topic.name} is easier now.")
            )
        else:
            ideas.practice.append(
                Idea(
                    ref,
                    f"Go over again: {topic.name}",
                    f"{names[subject]}. You got {topic.right} of {topic.asked} right lately. "
                    "Read why each answer is right.",
                    f"/practice/{test.id}",
                )
            )

    exams = [exam for exam in EXAMS.values() if exam.career == slug]
    # A subject nobody asked for would only be in the way, so this follows the goal's exam.
    waiting = [
        (latest[name].started_at if name in latest else datetime.min.replace(tzinfo=UTC), name)
        for name in dict.fromkeys(part.subject for exam in exams for part in exam.parts)
        if name not in weak_subjects
    ]
    recent_exam = any(
        test.parts and test.finished_at and test.finished_at > datetime.now(UTC) - A_WEEK
        for test in finished
    ) or any(ref.startswith("exam:") for ref in this_week)
    if exams and not home.open and not recent_exam and len(finished) >= TESTS_BEFORE_AN_EXAM:
        exam = exams[0]
        ideas.exam = Idea(
            f"exam:{exam.id}",
            f"Full-length exam: {exam.name}",
            "Once a week is enough. The last 15 minutes are for reading the explanations.",
            f"/practice/exams/{exam.id}",
            sum(part.minutes for part in exam.parts) + 15,
        )
    if not waiting:
        return []
    subject = min(waiting)[1]
    return [_short_test(subject, names[subject], "10 questions from a subject in your exam.")]


def _short_test(subject: str, name: str, why: str) -> Idea:
    return Idea(f"test:{subject}", f"Short test: {name}", why, f"/practice#{subject}")


def _add_study(
    ideas: Ideas,
    session: Session,
    user_id: UUID,
    roadmap: RoadmapOutput,
    slug: str,
    styles: Sequence[str],
    done: dict[str, PlanTask],
) -> None:
    steps = [step for step in roadmap.steps if step.progress is None]
    order = {f"{slug}/{step.key}": place for place, step in enumerate(steps)}
    liked = {kind for style in styles for kind in KINDS_FOR.get(style, ())}

    def place(resource: ResourceOutput) -> int:
        return min(order[step] for step in resource.steps if step in order)

    useful = [
        resource
        for resource in find(session, user_id, Wanted(career=slug))
        if order.keys() & set(resource.steps)
        # Once is enough for a syllabus.
        and not (resource.kind == "syllabus" and f"resource:{resource.id}" in done)
        and not _is_short_video(resource)
    ]
    useful.sort(key=lambda one: (place(one), one.kind != "syllabus", one.kind not in liked))
    ideas.study += [
        Idea(
            f"resource:{one.id}",
            f"{WHAT_TO_DO[one.kind]}: {one.title}",
            f"For your roadmap step “{steps[place(one)].heading}”. From {one.publisher}.",
            f"/learn/videos/{one.id}" if one.kind == "video" else one.url,
            15 if one.kind == "syllabus" else LONGEST,
        )
        for one in useful
    ]
    if steps and not any(place(one) == 0 for one in useful):
        ref = f"step:{slug}/{steps[0].key}"
        if ref not in done:
            ideas.practice.insert(
                0,
                Idea(
                    ref,
                    f"Check your next step: {steps[0].heading}",
                    "Read it on your roadmap and open its official source.",
                    "/roadmap",
                ),
            )


def _is_short_video(resource: ResourceOutput) -> bool:
    """One lesson would leave study time empty. A list of videos or a full course fills it."""
    return (
        resource.kind == "video"
        and "list=" not in resource.url
        and "course" not in resource.title.lower()
    )


def _add_pdf(ideas: Ideas, session: Session, user_id: UUID) -> None:
    recently = datetime.now(UTC) - STILL_FRESH
    unread = [
        pdf
        for pdf in all_pdfs(session, user_id)
        if pdf.opened_at > recently and (pdf.pages is None or pdf.page < pdf.pages)
    ]
    if unread:
        pdf = max(unread, key=lambda one: one.opened_at)
        ideas.study.insert(
            1,
            Idea(
                f"pdf:{pdf.id}",
                f"Read on: {pdf.title}",
                f"Your PDF, from page {pdf.page}.",
                f"/learn/pdfs/{pdf.id}",
                LONGEST,
                pdf.id,
            ),
        )
