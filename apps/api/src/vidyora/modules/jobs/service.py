"""Finds jobs."""

import re

from sqlalchemy import ColumnElement, and_, case, func, select, true
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.orm import Session

from vidyora.core.errors import AppError
from vidyora.modules.jobs.models import Job
from vidyora.modules.jobs.schemas import FieldOutput, JobResults, JobSearch, JobSummary

PAGE = 60


def search(session: Session, wanted: JobSearch) -> JobResults:
    """Every word must start a word in the same name, so "ias" does not find "liaison"."""
    words = [rf"\m{re.escape(word)}" for word in wanted.q.split()]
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
    # First titles that begin with the search, then other titles, then other names for a job.
    closest = case(
        (Job.title.istartswith(" ".join(wanted.q.split()), autoescape=True), 0),
        (and_(true(), *in_title), 1),
        else_=2,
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
        jobs=[JobSummary.model_validate(job) for job in jobs],
        fields=[FieldOutput(name=name, jobs=count) for name, count in fields],
    )


def get(session: Session, slug: str) -> Job:
    job = session.get(Job, slug)
    if job is None:
        raise AppError(404, "job_not_found", "We don't have this job yet.")
    return job
