"""Create the list of every job.

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "jobs",
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("code", sa.String(10), nullable=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("field", sa.String(60), nullable=False),
        sa.Column("summary", sa.String(1000), nullable=False),
        sa.Column("education", sa.SmallInteger(), nullable=True),
        sa.Column("tasks", postgresql.ARRAY(sa.String(500)), nullable=False),
        sa.Column("other_names", postgresql.ARRAY(sa.String(200)), nullable=False),
        sa.CheckConstraint("education BETWEEN 2 AND 5", name=op.f("ck_jobs_education_known")),
        sa.PrimaryKeyConstraint("slug", name=op.f("pk_jobs")),
        sa.UniqueConstraint("code", name=op.f("uq_jobs_code")),
        sa.UniqueConstraint("title", name=op.f("uq_jobs_title")),
    )
    op.create_index(op.f("ix_jobs_field"), "jobs", ["field"])
    # The backend can read shared knowledge but never change it.
    op.execute("GRANT SELECT ON jobs TO vidyora_app")


def downgrade() -> None:
    op.drop_table("jobs")
