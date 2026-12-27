"""News from official websites: only titles, dates and links.

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "news_items",
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("title", sa.String(400), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("url", name=op.f("pk_news_items")),
    )
    op.create_index(op.f("ix_news_items_published_at"), "news_items", ["published_at"])
    op.create_table(
        "news_visits",
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("tried_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("source", name=op.f("pk_news_visits")),
    )
    # Nothing here is about a student. The worker uses the same restricted account as the backend.
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON news_items, news_visits TO vidyora_app")


def downgrade() -> None:
    op.drop_table("news_visits")
    op.drop_table("news_items")
