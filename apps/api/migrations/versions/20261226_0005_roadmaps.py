"""Give each career step a lasting name, and remember which steps a student has done.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Career facts are copied from careers.json again right after every migration.
    op.execute("DELETE FROM career_facts")
    op.add_column("career_facts", sa.Column("key", sa.String(60), nullable=False))
    op.create_unique_constraint("uq_career_facts_key", "career_facts", ["career_slug", "key"])
    op.create_table(
        "step_progress",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_slug", sa.String(60), nullable=False),
        sa.Column("step_key", sa.String(60), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('done', 'not_for_me')", name=op.f("ck_step_progress_status_known")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_step_progress_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "user_id", "career_slug", "step_key", name=op.f("pk_step_progress")
        ),
    )
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON step_progress TO vidyora_app")
    op.execute("ALTER TABLE step_progress ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY own_rows ON step_progress TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.drop_table("step_progress")
    op.drop_constraint("uq_career_facts_key", "career_facts")
    op.drop_column("career_facts", "key")
