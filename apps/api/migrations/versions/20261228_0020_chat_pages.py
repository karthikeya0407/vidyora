"""Pages of a PDF that students show to the chat, and their permission for it.

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def _belongs_to(column: str, parent: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        [f"{parent}.id"],
        name=op.f(f"fk_chat_pages_{column}_{parent}"),
        ondelete="CASCADE",
    )


def upgrade() -> None:
    op.add_column(
        "ai_permissions",
        sa.Column("pdf_pages_agreed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "chat_pages",
        sa.Column("turn_id", sa.Uuid(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("pdf_id", sa.Uuid(), nullable=False),
        sa.Column("picture", sa.LargeBinary(), nullable=False),
        _belongs_to("turn_id", "chat_turns"),
        _belongs_to("user_id", "users"),
        _belongs_to("pdf_id", "pdfs"),
        sa.PrimaryKeyConstraint("turn_id", "page", name=op.f("pk_chat_pages")),
    )
    op.create_index("ix_chat_pages_pdf_id", "chat_pages", ["pdf_id"])
    # Pictures are already compressed, so PostgreSQL should not spend time trying again.
    op.execute("ALTER TABLE chat_pages ALTER COLUMN picture SET STORAGE EXTERNAL")
    op.execute("GRANT SELECT, INSERT, DELETE ON chat_pages TO vidyora_app")
    op.execute("ALTER TABLE chat_pages ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY own_rows ON chat_pages TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.drop_table("chat_pages")
    op.drop_column("ai_permissions", "pdf_pages_agreed_at")
