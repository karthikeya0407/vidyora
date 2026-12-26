"""Makes practice tests, keeps the answers and shows what to study again."""

from collections import Counter, defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from random import SystemRandom
from uuid import UUID

from sqlalchemy import String, cast, func, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.practice.models import PracticeTest
from vidyora.modules.practice.questions import Question, questions, subjects
from vidyora.modules.practice.schemas import (
    AnswerInput,
    OpenTest,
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
                    [test for test in done if test.subject == subject.id][:RECENT_TESTS],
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
            )
            for test in done[:MOST_SHOWN]
            if test.finished_at
        ],
    )


def start(session: Session, user_id: UUID, wanted: StartInput) -> UUID:
    """Gives back the test that is already open, if there is one."""
    subject = subjects().get(wanted.subject)
    if subject is None:
        raise AppError(404, "subject_not_found", "We don’t have this subject.")
    # Two quick presses wait for each other here, and then both get the same test.
    session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(str(user_id), 11))))
    tests = all_tests(session, user_id)
    if running := next((test for test in tests if test.finished_at is None), None):
        return running.id
    seen = Counter(question for test in tests for question in test.questions)
    now = datetime.now(UTC)
    test = PracticeTest(
        user_id=user_id,
        subject=subject.id,
        questions=choose([one for one in subject.questions if not one.retired], seen),
        answers={},
        started_at=now,
        ends_at=now + timedelta(minutes=MINUTES) if wanted.timed else None,
    )
    session.add(test)
    session.commit()
    return test.id


def choose(pool: Sequence[Question], seen: Counter[str]) -> list[str]:
    """Takes turns between the topics, and begins with the questions seen least."""
    topics: defaultdict[str, list[str]] = defaultdict(list)
    for one in sorted(pool, key=lambda one: (seen[one.id], chance.random())):
        topics[one.topic].append(one.id)
    order = list(topics.values())
    chance.shuffle(order)
    chosen: list[str] = []
    while len(chosen) < QUESTIONS and any(order):
        chosen += [topic.pop(0) for topic in order if topic][: QUESTIONS - len(chosen)]
    chance.shuffle(chosen)
    return chosen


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
        questions=[
            QuestionOutput(
                id=one.id,
                topic=one.topic,
                question=one.question,
                options=one.options,
                chosen=test.answers.get(one.id),
                answer=one.answer if finished else None,
                why=one.why if finished else None,
            )
            for one in (known[key] for key in test.questions)
        ],
    )


def answer(session: Session, user_id: UUID, test_id: UUID, data: AnswerInput) -> None:
    test = _get(session, user_id, test_id)
    if data.question not in test.questions:
        raise AppError(422, "no_such_question", "This test has no such question.")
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
            or_(PracticeTest.ends_at.is_(None), PracticeTest.ends_at > func.now()),
        )
        .values(answers=answers)
        .returning(PracticeTest.id)
        .execution_options(synchronize_session=False)
    ).first()
    session.commit()
    if changed is None:
        raise FINISHED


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
    known = questions()
    return sum(test.answers.get(key) == known[key].answer for key in test.questions)


def _finish_late_tests(session: Session, user_id: UUID) -> None:
    """A student may close the page and never come back, so time runs out here."""
    session.execute(
        update(PracticeTest)
        .where(
            PracticeTest.user_id == user_id,
            PracticeTest.finished_at.is_(None),
            PracticeTest.ends_at <= func.now(),
        )
        .values(finished_at=PracticeTest.ends_at)
        .execution_options(synchronize_session=False)
    )


def _get(session: Session, user_id: UUID, test_id: UUID) -> PracticeTest:
    test = session.scalar(
        select(PracticeTest).where(PracticeTest.id == test_id, PracticeTest.user_id == user_id)
    )
    if test is None:
        raise NOT_FOUND
    return test


def _name(test: PracticeTest) -> str:
    return subjects()[test.subject].name


def _topics(names: Sequence[str], tests: Sequence[PracticeTest]) -> list[TopicOutput]:
    """Questions left empty count as not known yet."""
    asked: Counter[str] = Counter()
    right: Counter[str] = Counter()
    known = questions()
    for test in tests:
        for one in (known[key] for key in test.questions):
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
