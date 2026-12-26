"""What comes first in the study plan, and the student's exam date.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plan_settings",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("first", sa.String(20), nullable=True),
        sa.Column("exam_name", sa.String(100), nullable=True),
        sa.Column("exam_day", sa.Date(), nullable=True),
        sa.CheckConstraint(
            "(exam_name IS NULL) = (exam_day IS NULL)", name=op.f("ck_plan_settings_exam_whole")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_plan_settings_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_plan_settings")),
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON plan_settings TO vidyora_app")
    op.execute("ALTER TABLE plan_settings ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY own_rows ON plan_settings TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.drop_table("plan_settings")
