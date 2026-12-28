"""Connects the migration tool to VIDYORA's database settings."""

from alembic import context
from sqlalchemy import create_engine, pool

from vidyora.core.database import Base
from vidyora.core.settings import get_settings
from vidyora.modules.ai import models as ai_models  # noqa: F401
from vidyora.modules.careers import models as career_models  # noqa: F401
from vidyora.modules.chat import models as chat_models  # noqa: F401
from vidyora.modules.identity import models as identity_models  # noqa: F401  (registers tables)
from vidyora.modules.jobs import models as job_models  # noqa: F401
from vidyora.modules.library import models as library_models  # noqa: F401
from vidyora.modules.pdfs import models as pdfs_models  # noqa: F401
from vidyora.modules.planner import models as planner_models  # noqa: F401
from vidyora.modules.practice import models as practice_models  # noqa: F401
from vidyora.modules.profiles import models as profile_models  # noqa: F401
from vidyora.modules.projects import models as project_models  # noqa: F401
from vidyora.modules.resumes import models as resume_models  # noqa: F401
from vidyora.modules.roadmaps import models as roadmap_models  # noqa: F401


def run_migrations() -> None:
    # Tests pass their own database address; otherwise use the one from .env.
    url = context.config.attributes.get("database_url") or get_settings().database_url
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported.")
run_migrations()
