"""Password rules and password protection."""

import re
from functools import lru_cache
from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from vidyora.core.errors import AppError
from vidyora.core.settings import get_settings

MIN_LENGTH = 12
MAX_LENGTH = 128
COMMON_PARTS = re.compile(
    r"password|passw0rd|qwerty|asdfgh|zxcvbn|welcome|iloveyou|letmein|admin|abcdef|vidyora"
)


def make_hasher(light: bool) -> PasswordHasher:
    # Passwords saved with either choice keep working after a change.
    if light:
        return PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
    return PasswordHasher()


_hasher = make_hasher(get_settings().light_passwords)
# Each check needs up to 64 MB of memory for a moment, on purpose. Others wait their turn.
_few_at_once = BoundedSemaphore(2)


def check_strength(password: str, email: str) -> None:
    """Refuses passwords that attackers try first."""
    # What remains once common words, the person's own email and digits are taken away?
    remainder = COMMON_PARTS.sub("", password.lower().replace(email.split("@")[0], ""))
    remainder = re.sub(r"[\d\W_]+", "", remainder)
    if len(set(password)) < 6 or len(remainder) < 4:
        raise AppError(
            422,
            "weak_password",
            "That password is easy to guess. Try three or four unrelated words.",
        )


def hash_password(password: str) -> str:
    with _few_at_once:
        return _hasher.hash(password)


@lru_cache
def _decoy_hash() -> str:
    return _hasher.hash("no account has this password")


def verify_password(password: str, password_hash: str | None) -> bool:
    """With no hash, does the same amount of work, so timing does not reveal who has an account."""
    with _few_at_once:
        try:
            _hasher.verify(password_hash or _decoy_hash(), password)
        except VerificationError, InvalidHashError:
            return False
    return password_hash is not None
