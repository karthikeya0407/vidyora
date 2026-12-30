"""Makes practice tests, keeps the answers and shows what to study again."""

from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from random import SystemRandom
from typing import Any
from uuid import UUID

from sqlalchemy import String, cast, func, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.identity.rate_limits import TESTS, allow
from vidyora.modules.practice.exams import EXAMS, PENALTY
from vidyora.modules.practice.models import PracticeTest
from vidyora.modules.practice.questions import Question, questions, subject_of, subjects
from vidyora.modules.practice.schemas import (
    AnswerInput,
    OpenTest,
    PartOutput,
    PastTest,
    PracticeHome,
    QuestionOutput,
    StartInput,
    SubjectOutput,
    TestOutput,
    TopicOutput,
)

QUESTIONS = 10
MINUTES = 10
MOST_SHOWN = 20
# A topic is judged on the last few tests, so old mistakes stop counting once they are corrected.
RECENT_TESTS = 5
ENOUGH_ANSWERS = 3
WEAK_BELOW = 0.6

NOT_FOUND = AppError(404, "test_not_found", "This test is not in your list.")
FINISHED = AppError(409, "test_finished", "This test is finished, so answers can’t change.")

chance = SystemRandom()


def get_home(session: Session, user_id: UUID) -> PracticeHome:
    tests = all_tests(session, user_id)
    running = next((test for test in tests if test.finished_at is None), None)
    done = [test for test in tests if test.finished_at]
    return PracticeHome(
        questions=QUESTIONS,
        minutes=MINUTES,
        subjects=[
            SubjectOutput(
                id=subject.id,
                name=subject.name,
                about=subject.about,
                topics=_topics(
                    [one.topic for one in subject.questions if not one.retired],
                    subject.id,
                    done,
                ),
            )
            for subject in subjects().values()
        ],
        open=OpenTest(id=running.id, subject=_name(running)) if running else None,
        past=[
            PastTest(
                id=test.id,
                subject=_name(test),
                finished_at=test.finished_at,
                right=count_right(test),
                total=len(test.questions),
                marks=_total(test),
                out_of=_out_of(test),
            )
            for test in done[:MOST_SHOWN]
            if test.finished_at
        ],
        exams=list(EXAMS.values()),
    )


def start(session: Session, user_id: UUID, wanted: StartInput) -> UUID:
    """Gives back the test that is already open, if there is one."""
    subject = subjects().get(wanted.subject)
    exam = EXAMS.get(wanted.subject)
    if subject is None and exam is None:
        raise AppError(404, "subject_not_found", "We don’t have this subject.")
    # Looked at before the lock, because counting saves the session and would open the lock again.
    if not session.scalar(
        select(PracticeTest.id).where(
            PracticeTest.user_id == user_id, PracticeTest.finished_at.is_(None)
        )
    ) and not allow(session, TESTS, str(user_id)):
        raise AppError(429, "too_many_tests", "You’ve started 100 tests today. Try again tomorrow.")
    # Two quick presses wait for each other here, and then both get the same test.
    session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(str(user_id), 11))))
    tests = all_tests(session, user_id)
    if running := next((test for test in tests if test.finished_at is None), None):
        return running.id
    seen = Counter(question for test in tests for question in test.questions)
    now = datetime.now(UTC)
    longer = Fraction(4, 3) if wanted.extra_time else 1
    sets = [(part.subject, part.questions) for part in exam.parts] if exam else []
    parts = exam and [
        part.model_dump() | {"minutes": float(part.minutes * longer)} for part in exam.parts
    ]
    minutes = parts[0]["minutes"] if parts else float(MINUTES * longer)
    test = PracticeTest(
        user_id=user_id,
        subject=wanted.subject,
        parts=parts,
        questions=[
            key
            for name, count in sets or [(wanted.subject, QUESTIONS)]
            for key in choose(
                [one for one in subjects()[name].questions if not one.retired], seen, count
            )
        ],
        answers={},
        started_at=now,
        ends_at=now + timedelta(minutes=minutes) if wanted.timed else None,
    )
    session.add(test)
    session.commit()
    return test.id


def choose(pool: Sequence[Question], seen: Counter[str], count: int) -> list[str]:
    """Takes turns between the topics, and begins with the questions seen least."""
    topics: defaultdict[str, list[str]] = defaultdict(list)
    for one in sorted(pool, key=lambda one: (seen[one.id], chance.random())):
        topics[one.topic].append(one.id)
    order = list(topics.values())
    chance.shuffle(order)
    chosen: list[str] = []
    while len(chosen) < count and any(order):
        chosen += [topic.pop(0) for topic in order if topic][: count - len(chosen)]
    chance.shuffle(chosen)
    # Reading questions come last, and those about the same text stay together.
    texts = {one.id: one.passage or "" for one in pool}
    return sorted(chosen, key=lambda key: texts[key])


def read(session: Session, user_id: UUID, test_id: UUID) -> TestOutput:
    _finish_late_tests(session, user_id)
    test = _get(session, user_id, test_id)
    finished = test.finished_at is not None
    left = None
    if test.ends_at and not finished:
        left = max(0, round((test.ends_at - datetime.now(UTC)).total_seconds()))
    known = questions()
    return TestOutput(
        id=test.id,
        subject=_name(test),
        finished=finished,
        seconds_left=left,
        right=count_right(test) if finished else None,
        parts=_parts(test),
        part=test.part,
        marks=_total(test) if finished else None,
        out_of=_out_of(test),
        questions=[
            QuestionOutput(
                part=part,
                passage=one.passage,
                id=one.id,
                topic=one.topic,
                question=one.question,
                options=one.options,
                chosen=test.answers.get(one.id),
                answer=one.answer if finished else None,
                why=one.why if finished else None,
                source=one.source if finished else None,
            )
            for part, keys in enumerate(_split(test))
            if finished or part == test.part
            for one in (known[key] for key in keys)
        ],
    )


def answer(session: Session, user_id: UUID, test_id: UUID, data: AnswerInput) -> None:
    _finish_late_tests(session, user_id)
    test = _get(session, user_id, test_id)
    if data.question not in test.questions:
        raise AppError(422, "no_such_question", "This test has no such question.")
    if data.question not in _split(test)[test.part]:
        raise AppError(409, "part_closed", "This part is closed, so its answers can’t change.")
    key = cast(data.question, String)
    answers = (
        PracticeTest.answers.op("-")(key)
        if data.choice is None
        else PracticeTest.answers.op("||")(cast({data.question: data.choice}, JSONB))
    )
    # One database step, so an answer can never slip in after the end.
    changed = session.execute(
        update(PracticeTest)
        .where(
            PracticeTest.id == test_id,
            PracticeTest.user_id == user_id,
            PracticeTest.finished_at.is_(None),
            PracticeTest.part == test.part,
            or_(PracticeTest.ends_at.is_(None), PracticeTest.ends_at > func.now()),
        )
        .values(answers=answers)
        .returning(PracticeTest.id)
        .execution_options(synchronize_session=False)
    ).first()
    session.commit()
    if changed is None:
        raise FINISHED


def next_part(session: Session, user_id: UUID, test_id: UUID, part: int) -> None:
    """Closes this part and opens the next one. Doing it twice is fine."""
    _finish_late_tests(session, user_id)
    test = _get(session, user_id, test_id, lock=True)
    if test.finished_at is None and test.part == part:
        _close_part(test, datetime.now(UTC))
    session.commit()


def finish(session: Session, user_id: UUID, test_id: UUID) -> None:
    """Finishing twice is fine: the first time counts."""
    _finish_late_tests(session, user_id)
    test = _get(session, user_id, test_id)
    if test.finished_at is None:
        test.finished_at = datetime.now(UTC)
        session.commit()


def all_tests(session: Session, user_id: UUID) -> Sequence[PracticeTest]:
    """The newest comes first."""
    _finish_late_tests(session, user_id)
    return session.scalars(
        select(PracticeTest)
        .where(PracticeTest.user_id == user_id)
        .order_by(PracticeTest.started_at.desc(), PracticeTest.id.desc())
    ).all()


def records(session: Session, user_id: UUID) -> list[dict[str, object]]:
    """For the download. The correct answers of a test that is still open stay hidden."""
    known = questions()
    return [
        {
            "subject": _name(test),
            "started_at": test.started_at,
            "finished_at": test.finished_at,
            "right": count_right(test) if test.finished_at else None,
            "marks": _total(test) if test.finished_at else None,
            "out_of": _out_of(test),
            "answers": [
                {
                    "question": one.question,
                    "your_answer": one.options[test.answers[one.id]]
                    if one.id in test.answers
                    else None,
                    "correct_answer": one.options[one.answer] if test.finished_at else None,
                }
                for one in (known[key] for key in test.questions)
            ],
        }
        for test in all_tests(session, user_id)
    ]


def count_right(test: PracticeTest) -> int:
    return _count(test, test.questions)[0]


def by_subject(test: PracticeTest) -> dict[str, tuple[int, int]]:
    """How many answers were right, and how many questions there were, for each subject."""
    names = [part["subject"] for part in test.parts or []] or [test.subject]
    return {
        name: (_count(test, keys)[0], len(keys))
        for name, keys in zip(names, _split(test), strict=True)
    }


def _finish_late_tests(session: Session, user_id: UUID) -> None:
    """A student may close the page and never come back, so time runs out here.

    In an exam each part starts when the one before it ends, even if nobody is looking.
    """
    now = datetime.now(UTC)
    late = session.scalars(
        select(PracticeTest)
        .where(
            PracticeTest.user_id == user_id,
            PracticeTest.finished_at.is_(None),
            PracticeTest.ends_at <= now,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()
    for test in late:
        while test.finished_at is None and test.ends_at and test.ends_at <= now:
            _close_part(test, test.ends_at)
    session.flush()


def _close_part(test: PracticeTest, moment: datetime) -> None:
    if test.parts and test.part + 1 < len(test.parts):
        test.part += 1
        if test.ends_at:
            test.ends_at = moment + timedelta(minutes=test.parts[test.part]["minutes"])
    else:
        test.finished_at = moment


def _split(test: PracticeTest) -> list[list[str]]:
    """The questions of each part. A short test is one single part."""
    if not test.parts:
        return [test.questions]
    found, start = [], 0
    for part in test.parts:
        found.append(test.questions[start : start + part["questions"]])
        start += part["questions"]
    return found


def _count(test: PracticeTest, keys: Sequence[str]) -> tuple[int, int]:
    """How many are right and how many are wrong. Empty answers are neither."""
    known = questions()
    right = sum(test.answers.get(key) == known[key].answer for key in keys)
    return right, sum(key in test.answers for key in keys) - right


def _marks(part: dict[str, Any], right: int, wrong: int) -> Fraction:
    return Fraction(part["marks"], part["questions"]) * (right - wrong * PENALTY)


def _parts(test: PracticeTest) -> list[PartOutput]:
    found = []
    for part, keys in zip(test.parts or [], _split(test), strict=False):
        right, wrong = _count(test, keys)
        done = test.finished_at is not None
        found.append(
            PartOutput(
                name=part["name"],
                questions=part["questions"],
                out_of=part["marks"],
                right=right if done else None,
                wrong=wrong if done else None,
                marks=round(float(_marks(part, right, wrong)), 2) if done else None,
            )
        )
    return found


def _total(test: PracticeTest) -> float | None:
    if not test.parts:
        return None
    pairs = zip(test.parts, _split(test), strict=True)
    return round(float(sum(_marks(part, *_count(test, keys)) for part, keys in pairs)), 2)


def _out_of(test: PracticeTest) -> int | None:
    return sum(part["marks"] for part in test.parts) if test.parts else None


def _get(session: Session, user_id: UUID, test_id: UUID, lock: bool = False) -> PracticeTest:
    query = select(PracticeTest).where(PracticeTest.id == test_id, PracticeTest.user_id == user_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    test = session.scalar(query)
    if test is None:
        raise NOT_FOUND
    return test


def _name(test: PracticeTest) -> str:
    return (EXAMS if test.parts else subjects())[test.subject].name


def _topics(names: Sequence[str], subject: str, tests: Sequence[PracticeTest]) -> list[TopicOutput]:
    """Looks at the last tests with this subject. Empty answers count as not known yet."""
    home = subject_of()
    recent = [
        (test, keys)
        for test in tests
        if (keys := [key for key in test.questions if home[key] == subject])
    ]
    asked: Counter[str] = Counter()
    right: Counter[str] = Counter()
    known = questions()
    for test, keys in recent[:RECENT_TESTS]:
        for one in (known[key] for key in keys):
            asked[one.topic] += 1
            right[one.topic] += test.answers.get(one.id) == one.answer
    return [
        TopicOutput(
            name=name,
            right=right[name],
            asked=asked[name],
            weak=asked[name] >= ENOUGH_ANSWERS and right[name] < WEAK_BELOW * asked[name],
        )
        for name in dict.fromkeys(names)
    ]
