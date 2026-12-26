"""Turn single questions into chats.

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

NOW = sa.text("now()")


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
        "chats",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_chats_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chats")),
    )
    op.create_index("ix_chats_user_id_updated_at", "chats", ["user_id", "updated_at"])
    op.create_table(
        "chat_turns",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("facts", postgresql.ARRAY(sa.String(121)), nullable=False),
        sa.Column("practice", sa.Boolean(), nullable=False),
        sa.Column("finished", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["chat_id"], ["chats.id"], name=op.f("fk_chat_turns_chat_id_chats"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_chat_turns_user_id_users"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chat_turns")),
    )
    op.create_index("ix_chat_turns_chat_id_created_at", "chat_turns", ["chat_id", "created_at"])
    # Each earlier question becomes its own chat.
    op.execute(
        """
        INSERT INTO chats (id, user_id, title, created_at, updated_at)
        SELECT id, user_id, left(regexp_replace(question, '\\s+', ' ', 'g'), 80),
               created_at, created_at
        FROM advice_entries
        """
    )
    op.execute(
        """
        INSERT INTO chat_turns
            (id, chat_id, user_id, question, answer, facts, practice, finished, created_at)
        SELECT id, id, user_id, question, answer,
               ARRAY(SELECT career_slug || '/' || key FROM unnest(fact_keys) AS key),
               practice, true, created_at
        FROM advice_entries
        """
    )
    _protect("chats")
    _protect("chat_turns")
    op.drop_table("advice_entries")
    # A chat sends more to the AI than a single question did, so everyone is asked again.
    op.execute("DELETE FROM ai_permissions")


def downgrade() -> None:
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
    _protect("advice_entries")
    op.drop_table("chat_turns")
    op.drop_table("chats")
