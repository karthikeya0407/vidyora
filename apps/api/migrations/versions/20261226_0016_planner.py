"""The daily study plan: its days, its tasks and a student's break.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def _user(table: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["user_id"], ["users.id"], name=op.f(f"fk_{table}_user_id_users"), ondelete="CASCADE"
    )


def upgrade() -> None:
    op.create_table(
        "plan_days",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("minutes", sa.SmallInteger(), nullable=False),
        sa.Column("career", sa.String(60), nullable=True),
        sa.Column("lighter", sa.Boolean(), nullable=False),
        _user("plan_days"),
        sa.PrimaryKeyConstraint("user_id", "day", name=op.f("pk_plan_days")),
    )
    op.create_table(
        "plan_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("ref", sa.String(150), nullable=False),
        sa.Column("title", sa.String(250), nullable=False),
        sa.Column("detail", sa.String(400), nullable=False),
        sa.Column("link", sa.String(500), nullable=False),
        sa.Column("minutes", sa.SmallInteger(), nullable=False),
        sa.Column("moved", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("pdf_id", sa.Uuid(), nullable=True),
        _user("plan_tasks"),
        sa.ForeignKeyConstraint(
            ["pdf_id"], ["pdfs.id"], name=op.f("fk_plan_tasks_pdf_id_pdfs"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_plan_tasks")),
        sa.UniqueConstraint("user_id", "day", "ref", name="uq_plan_tasks_once_a_day"),
    )
    op.create_table(
        "plan_breaks",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("back_on", sa.Date(), nullable=False),
        _user("plan_breaks"),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_plan_breaks")),
    )
    for table in ("plan_days", "plan_tasks", "plan_breaks"):
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO vidyora_app")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY own_rows ON {table} TO vidyora_app
            USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
            """
        )


def downgrade() -> None:
    for table in ("plan_breaks", "plan_tasks", "plan_days"):
        op.drop_table(table)
