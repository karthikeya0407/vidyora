"""Free study resources, and the ones students save.

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "resources",
        sa.Column("id", sa.String(60), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("title", sa.String(150), nullable=False),
        sa.Column("publisher", sa.String(200), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("about", sa.String(300), nullable=False),
        sa.Column("subjects", postgresql.ARRAY(sa.String(60)), nullable=False),
        sa.Column("note", sa.String(300), nullable=True),
        sa.Column("checked_on", sa.Date(), nullable=False),
        sa.Column("steps", postgresql.ARRAY(sa.String(121)), nullable=False),
        sa.CheckConstraint(
            "kind IN ('textbook', 'course', 'practice', 'syllabus', 'lab', 'guide')",
            name=op.f("ck_resources_kind_known"),
        ),
        sa.CheckConstraint("url LIKE 'https://%'", name=op.f("ck_resources_url_secure")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resources")),
    )
    op.create_table(
        "saved_resources",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("resource_id", sa.String(60), nullable=False),
        sa.Column(
            "saved_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_saved_resources_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resource_id"],
            ["resources.id"],
            name=op.f("fk_saved_resources_resource_id_resources"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", "resource_id", name=op.f("pk_saved_resources")),
    )
    op.execute("GRANT SELECT ON resources TO vidyora_app")
    op.execute("GRANT SELECT, INSERT, DELETE ON saved_resources TO vidyora_app")
    op.execute("ALTER TABLE saved_resources ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        CREATE POLICY own_rows ON saved_resources TO vidyora_app
        USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
        """
    )


def downgrade() -> None:
    op.drop_table("saved_resources")
    op.drop_table("resources")
