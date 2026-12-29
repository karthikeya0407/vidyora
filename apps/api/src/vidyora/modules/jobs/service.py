"""Finds jobs."""

import re

from sqlalchemy import ColumnElement, and_, any_, case, func, select, true
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.careers.models import Career
from vidyora.modules.jobs.models import Job
from vidyora.modules.jobs.schemas import FieldOutput, JobResults, JobSearch, JobSummary
from vidyora.modules.jobs.spelling import correct, words_in

PAGE = 60


def search(session: Session, wanted: JobSearch) -> JobResults:
    """Finds jobs. With nothing found, looks past the choices and then past typing mistakes."""
    results = _find(session, wanted)
    if results.total or not wanted.q.strip():
        return results
    if wanted.field or wanted.education:
        anywhere = JobSearch(q=wanted.q)
        results.elsewhere = _find(session, anywhere).total
        if results.elsewhere:
            return results
    fixed = correct(wanted.q, _known_words(session))
    if fixed is None:
        return results
    results = search(session, wanted.model_copy(update={"q": fixed}))
    results.corrected = fixed
    return results


def _known_words(session: Session) -> set[str]:
    names: list[str] = []
    for table in (Job, Career):
        for title, others in session.execute(select(table.title, table.other_names)):
            names += [title, *others]
    return words_in(names)


def _find(session: Session, wanted: JobSearch) -> JobResults:
    """Every word must start a word in the same name, so "ias" does not find "liaison"."""
    words = [_starts_a_word(word) for word in wanted.q.split()]
    rules: list[ColumnElement[bool]] = []
    in_title = [Job.title.regexp_match(word, "i") for word in words]
    if words:
        names = func.unnest(func.array_cat(array([Job.title]), Job.other_names)).table_valued(
            "name"
        )
        rules.append(
            select(names.c.name)
            .where(*[names.c.name.regexp_match(word, "i") for word in words])
            .correlate(Job)
            .exists()
        )
    if wanted.field:
        rules.append(Job.field == wanted.field)
    if wanted.education:
        rules.append(Job.education == wanted.education)

    total = session.scalar(select(func.count()).select_from(Job).where(*rules)) or 0
    # First titles that begin with the search, then jobs also called exactly that, then other
    # titles, then other names for a job.
    phrase = " ".join(wanted.q.split())
    called = func.lower(phrase) == any_(
        func.string_to_array(func.lower(func.array_to_string(Job.other_names, "\n")), "\n")
    )
    closest = case(
        (Job.title.istartswith(phrase, autoescape=True), 0),
        (called, 1),
        (and_(true(), *in_title), 2),
        else_=3,
    )
    jobs = session.scalars(
        select(Job)
        .where(*rules)
        .order_by(closest, Job.title)
        .limit(PAGE)
        .offset((wanted.page - 1) * PAGE)
    )
    fields = session.execute(
        select(Job.field, func.count()).group_by(Job.field).order_by(Job.field)
    )
    return JobResults(
        total=total,
        pages=-(-total // PAGE),
        jobs=[_summary(job, phrase) for job in jobs],
        fields=[FieldOutput(name=name, jobs=count) for name, count in fields],
    )


def _starts_a_word(word: str) -> str:
    # One or two letters must be the whole word, so "ai" does not find "airline".
    whole = len(word) <= 2 and word.isalnum()
    return rf"\m{re.escape(word)}" + (r"\M" if whole else "")


def _summary(job: Job, phrase: str) -> JobSummary:
    summary = JobSummary.model_validate(job)
    names = (name for name in job.other_names if name.lower() == phrase.lower())
    summary.known_as = next(names, None)
    return summary


def get(session: Session, slug: str) -> Job:
    job = session.get(Job, slug)
    if job is None:
        raise AppError(404, "job_not_found", "We don't have this job yet.")
    return job
