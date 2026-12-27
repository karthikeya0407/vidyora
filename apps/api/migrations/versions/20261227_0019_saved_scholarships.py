"""The scholarships each student saved.

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "saved_scholarships",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("scholarship_id", sa.String(60), nullable=False),
        sa.Column(
            "saved_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_saved_scholarships_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "scholarship_id", name=op.f("pk_saved_scholarships")),
    )
    op.execute("GRANT SELECT, INSERT, DELETE ON saved_scholarships TO vidyora_app")
    op.execute("ALTER TABLE saved_scholarships ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY own_rows ON saved_scholarships TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.drop_table("saved_scholarships")
