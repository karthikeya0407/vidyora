"""PDFs that students upload, their place in them, and their notes.

Revision ID: 0009
Revises: 0008
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

NOW = sa.text("now()")


def _belongs_to(table: str, column: str, parent: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        [f"{parent}.id"],
        name=op.f(f"fk_{table}_{column}_{parent}"),
        ondelete="CASCADE",
    )


def _protect(table: str) -> None:
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO vidyora_app")
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"""
        CREATE POLICY own_rows ON {table} TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def upgrade() -> None:
    op.create_table(
        "pdfs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(150), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("pages", sa.Integer(), nullable=True),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "page >= 1 AND page <= coalesce(pages, 1)", name=op.f("ck_pdfs_page_exists")
        ),
        _belongs_to("pdfs", "user_id", "users"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pdfs")),
    )
    op.create_index("ix_pdfs_user_id_opened_at", "pdfs", ["user_id", "opened_at"])
    op.create_table(
        "pdf_files",
        sa.Column("pdf_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        _belongs_to("pdf_files", "pdf_id", "pdfs"),
        _belongs_to("pdf_files", "user_id", "users"),
        sa.PrimaryKeyConstraint("pdf_id", name=op.f("pk_pdf_files")),
    )
    # PDFs are already compressed, so PostgreSQL should not spend time trying again.
    op.execute("ALTER TABLE pdf_files ALTER COLUMN content SET STORAGE EXTERNAL")
    op.create_table(
        "pdf_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pdf_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        _belongs_to("pdf_notes", "pdf_id", "pdfs"),
        _belongs_to("pdf_notes", "user_id", "users"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pdf_notes")),
    )
    op.create_index("ix_pdf_notes_pdf_id_page", "pdf_notes", ["pdf_id", "page"])
    for table in ["pdfs", "pdf_files", "pdf_notes"]:
        _protect(table)


def downgrade() -> None:
    op.drop_table("pdf_notes")
    op.drop_table("pdf_files")
    op.drop_table("pdfs")
