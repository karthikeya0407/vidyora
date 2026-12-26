"""Password rules and password protection."""

import re
from functools import lru_cache

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from vidyora.core.errors import AppError

MIN_LENGTH = 12
MAX_LENGTH = 128
COMMON_PARTS = re.compile(
    r"password|passw0rd|qwerty|asdfgh|zxcvbn|welcome|iloveyou|letmein|admin|abcdef|vidyora"
)

_hasher = PasswordHasher()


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
    return _hasher.hash(password)


@lru_cache
def _decoy_hash() -> str:
    return _hasher.hash("no account has this password")


def verify_password(password: str, password_hash: str | None) -> bool:
    """With no hash, does the same amount of work, so timing does not reveal who has an account."""
    try:
        _hasher.verify(password_hash or _decoy_hash(), password)
    except VerificationError, InvalidHashError:
        return False
    return password_hash is not None
