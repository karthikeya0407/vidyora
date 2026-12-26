"""Works out whether the backend is able to serve students."""

import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from vidyora.modules.system.schemas import Readiness

logger = logging.getLogger(__name__)


def check_readiness(session: Session) -> Readiness:
    try:
        # The first migration turns on pgvector, so its presence proves migrations have run.
        migrated = session.scalar(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
    except SQLAlchemyError as error:
        # Details go to the private log only; visitors see just "unavailable".
        logger.warning("Database check failed: %s", type(error).__name__)
        return Readiness(status="unavailable", database="unavailable")
    if migrated is None:
        return Readiness(status="unavailable", database="needs_migration")
    return Readiness(status="ok", database="ok")
