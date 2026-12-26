"""Whether the student stopped an answer, and whether it helped.

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "chat_turns",
        sa.Column("stopped", sa.Boolean(), server_default=sa.false(), nullable=False),
    )
    op.add_column("chat_turns", sa.Column("helpful", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("chat_turns", "helpful")
    op.drop_column("chat_turns", "stopped")
