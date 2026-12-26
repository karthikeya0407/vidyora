from datetime import date

import pytest
from pydantic import ValidationError

from vidyora.core.settings import Settings
from vidyora.modules.identity.service import age_on


@pytest.mark.parametrize(
    ("birth", "today", "age"),
    [
        (date(2008, 12, 27), date(2026, 12, 26), 17),
        (date(2008, 12, 26), date(2026, 12, 26), 18),
        (date(2008, 2, 29), date(2026, 2, 28), 17),
        (date(2008, 2, 29), date(2026, 3, 1), 18),
    ],
)
def test_age(birth: date, today: date, age: int) -> None:
    assert age_on(birth, today) == age


def test_production_requires_https() -> None:
    with pytest.raises(ValidationError, match="https"):
        Settings(
            environment="production", postgres_user="u", postgres_password="p", postgres_db="d"
        )
