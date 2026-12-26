"""Practice tests with several parts, like the real exams.

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("practice_tests", sa.Column("parts", JSONB(), nullable=True))
    op.add_column(
        "practice_tests",
        sa.Column("part", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
    )


def downgrade() -> None:
    op.execute("DELETE FROM practice_tests WHERE parts IS NOT NULL")
    op.drop_column("practice_tests", "part")
    op.drop_column("practice_tests", "parts")
