"""Videos in the study library.

Revision ID: 0025
Revises: 0024
"""

from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None

NAME = op.f("ck_resources_kind_known")
BEFORE = "'textbook', 'course', 'practice', 'syllabus', 'lab', 'guide'"


def upgrade() -> None:
    op.drop_constraint(NAME, "resources", type_="check")
    op.create_check_constraint(NAME, "resources", f"kind IN ({BEFORE}, 'video')")


def downgrade() -> None:
    op.execute("DELETE FROM resources WHERE kind = 'video'")
    op.drop_constraint(NAME, "resources", type_="check")
    op.create_check_constraint(NAME, "resources", f"kind IN ({BEFORE})")
