"""Create the shared career tables.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.String(60), nullable=False),
        sa.Column("publisher", sa.String(200), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("dated", sa.String(60), nullable=True),
        sa.Column("checked_on", sa.Date(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sources")),
    )
    op.create_table(
        "careers",
        sa.Column("slug", sa.String(60), nullable=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("other_names", postgresql.ARRAY(sa.String(100)), nullable=False),
        sa.Column("field", sa.String(60), nullable=False),
        sa.Column("summary", sa.String(300), nullable=False),
        sa.Column("tasks", postgresql.ARRAY(sa.String(200)), nullable=False),
        sa.Column("not_confirmed", postgresql.ARRAY(sa.String(300)), nullable=False),
        sa.PrimaryKeyConstraint("slug", name=op.f("pk_careers")),
        sa.UniqueConstraint("title", name=op.f("uq_careers_title")),
    )
    op.create_table(
        "career_facts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("career_slug", sa.String(60), nullable=False),
        sa.Column("country_code", sa.String(2), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("heading", sa.String(100), nullable=False),
        sa.Column("detail", sa.String(500), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("source_id", sa.String(60), nullable=True),
        sa.CheckConstraint(
            "status IN ('official', 'trusted', 'ai_suggestion', 'unverified')",
            name=op.f("ck_career_facts_status_known"),
        ),
        sa.CheckConstraint(
            "source_id IS NOT NULL OR status IN ('ai_suggestion', 'unverified')",
            name=op.f("ck_career_facts_verified_needs_source"),
        ),
        sa.ForeignKeyConstraint(
            ["career_slug"],
            ["careers.slug"],
            name=op.f("fk_career_facts_career_slug_careers"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_career_facts_source_id_sources")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_career_facts")),
        sa.UniqueConstraint(
            "career_slug", "country_code", "position", name=op.f("uq_career_facts_career_slug")
        ),
    )
    # The backend can read shared knowledge but never change it.
    op.execute("GRANT SELECT ON sources, careers, career_facts TO vidyora_app")


def downgrade() -> None:
    op.drop_table("career_facts")
    op.drop_table("careers")
    op.drop_table("sources")
