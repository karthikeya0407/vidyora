"""Remember permission to use the AI, questions with their answers, and what the AI costs.

Revision ID: 0006
Revises: 0005
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "ai_spending",
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("nanodollars", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("calls", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("input_tokens", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("output_tokens", sa.BigInteger(), server_default=sa.text("0"), nullable=False),
        sa.PrimaryKeyConstraint("month", name=op.f("pk_ai_spending")),
    )
    # No DELETE: the backend must not be able to forget what was spent.
    op.execute("GRANT SELECT, INSERT, UPDATE ON ai_spending TO vidyora_app")

    op.create_table(
        "ai_permissions",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("company", sa.String(60), nullable=False),
        sa.Column("agreed_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_ai_permissions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_ai_permissions")),
    )
    op.create_table(
        "advice_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_slug", sa.String(60), nullable=False),
        sa.Column("question", sa.String(500), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("fact_keys", postgresql.ARRAY(sa.String(60)), nullable=False),
        sa.Column("practice", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_advice_entries_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_advice_entries")),
    )
    op.create_index(
        "ix_advice_entries_user_id_created_at", "advice_entries", ["user_id", "created_at"]
    )
    for table in ("ai_permissions", "advice_entries"):
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO vidyora_app")
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY own_rows ON {table} TO vidyora_app
            USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
            """
        )


def downgrade() -> None:
    op.drop_table("advice_entries")
    op.drop_table("ai_permissions")
    op.drop_table("ai_spending")
