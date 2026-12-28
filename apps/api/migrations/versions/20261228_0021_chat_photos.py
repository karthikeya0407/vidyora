"""Photos that students show to the chat, and their permission for them.

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ai_permissions",
        sa.Column("photos_agreed_at", sa.DateTime(timezone=True), nullable=True),
    )
    # A photo is kept like a page of a PDF, but it belongs to no PDF.
    op.alter_column("chat_pages", "pdf_id", nullable=True)


def downgrade() -> None:
    op.execute("DELETE FROM chat_pages WHERE pdf_id IS NULL")
    op.alter_column("chat_pages", "pdf_id", nullable=False)
    op.drop_column("ai_permissions", "photos_agreed_at")
