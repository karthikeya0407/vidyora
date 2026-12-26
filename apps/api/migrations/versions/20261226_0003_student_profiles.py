"""Create student profile tables, and let the backend use a restricted account.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

PRIVATE_TABLES = ["student_profiles", "career_goals", "profile_items"]
ACCOUNT_TABLES = ["users", "sessions", "email_tokens", "rate_limits"]


def protect_private_tables() -> None:
    # The account belongs to the whole server, so it may already exist. It gets its password
    # and the right to log in from vidyora.core.prepare_database, never from this file.
    op.execute(
        """
        DO $$ BEGIN
            CREATE ROLE vidyora_app NOLOGIN;
        EXCEPTION WHEN duplicate_object OR unique_violation THEN NULL;
        END $$
        """
    )
    for table in ACCOUNT_TABLES + PRIVATE_TABLES:
        op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO vidyora_app")
    # The backend can add to the audit record but never change or erase it.
    op.execute("GRANT SELECT, INSERT ON audit_events TO vidyora_app")

    for table in PRIVATE_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY own_rows ON {table} TO vidyora_app
            USING (user_id = nullif(current_setting('app.user_id', true), '')::uuid)
            """
        )


def upgrade() -> None:
    op.create_table(
        "career_goals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=100), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_career_goals_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_career_goals")),
    )
    op.create_index(
        "uq_career_goals_primary",
        "career_goals",
        ["user_id"],
        unique=True,
        postgresql_where="is_primary",
    )
    op.create_index(
        "uq_career_goals_title",
        "career_goals",
        ["user_id", sa.literal_column("lower(title)")],
        unique=True,
    )
    op.create_table(
        "profile_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("level", sa.String(length=20), nullable=True),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('subject', 'interest', 'skill', 'strength', 'difficulty', 'learning_style')",
            name=op.f("ck_profile_items_kind_known"),
        ),
        sa.CheckConstraint(
            "level IS NULL OR kind = 'skill'", name=op.f("ck_profile_items_level_only_for_skills")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_profile_items_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_profile_items")),
    )
    op.create_index(
        "uq_profile_items_label",
        "profile_items",
        ["user_id", "kind", sa.literal_column("lower(label)")],
        unique=True,
    )
    op.create_table(
        "student_profiles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("country_code", sa.String(length=2), nullable=True),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("education_level", sa.String(length=30), nullable=True),
        sa.Column("education_detail", sa.String(length=100), nullable=True),
        sa.Column("stream", sa.String(length=100), nullable=True),
        sa.Column("goal_undecided", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("goal_reason", sa.String(length=300), nullable=True),
        sa.Column("goal_knowledge", sa.String(length=30), nullable=True),
        sa.Column("language", sa.String(length=100), nullable=True),
        sa.Column("budget", sa.String(length=30), nullable=True),
        sa.Column(
            "study_days",
            postgresql.ARRAY(sa.SmallInteger()),
            server_default=sa.text("'{}'::smallint[]"),
            nullable=False,
        ),
        sa.Column("daily_minutes", sa.SmallInteger(), nullable=True),
        sa.Column("study_time", sa.String(length=30), nullable=True),
        sa.Column("next_step", sa.String(length=30), server_default="place", nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "daily_minutes BETWEEN 5 AND 960", name=op.f("ck_student_profiles_daily_minutes_range")
        ),
        sa.CheckConstraint(
            "study_days <@ ARRAY[1,2,3,4,5,6,7]::smallint[]",
            name=op.f("ck_student_profiles_study_days_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_student_profiles_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_student_profiles")),
    )
    protect_private_tables()


def downgrade() -> None:
    op.drop_table("student_profiles")
    op.drop_index("uq_profile_items_label", table_name="profile_items")
    op.drop_table("profile_items")
    op.drop_index("uq_career_goals_title", table_name="career_goals")
    op.drop_index(
        "uq_career_goals_primary", table_name="career_goals", postgresql_where="is_primary"
    )
    op.drop_table("career_goals")
    for table in ACCOUNT_TABLES + ["audit_events"]:
        op.execute(f"REVOKE ALL ON {table} FROM vidyora_app")
