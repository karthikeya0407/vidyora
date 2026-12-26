"""How the chat explains, what it remembers and whether it may use practice results.

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chat_settings",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("way", sa.String(20), nullable=True),
        sa.Column("share_results", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("notes", ARRAY(sa.String(200)), server_default="{}", nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_chat_settings_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_chat_settings")),
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON chat_settings TO vidyora_app")
    op.execute("ALTER TABLE chat_settings ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY own_rows ON chat_settings TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.drop_table("chat_settings")
