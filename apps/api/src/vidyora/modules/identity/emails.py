"""The words in our account emails."""

from vidyora.core.mail import Mail

# Tokens sit after "#". Browsers never send that part to a server, so it stays out of logs.


def _hello(name: str | None) -> str:
    return f"Hello {name},\n\n" if name else "Hello,\n\n"


def verify_email(to: str, public_url: str, token: str) -> Mail:
    """Without the name: a stranger could type an advertisement there and anyone's address."""
    return Mail(
        to,
        "Confirm your email for VIDYORA",
        "Hello,\n\n"
        "Open this link and enter your password to finish creating your account:\n\n"
        f"{public_url}/verify-email#{token}\n\n"
        "The link works once, for 24 hours. If you did not ask for this, ignore this email.\n",
    )


def already_registered(to: str, name: str, public_url: str) -> Mail:
    return Mail(
        to,
        "You already have a VIDYORA account",
        f"Hello {name},\n\n"
        "Someone tried to register with this email address, which already has an account.\n\n"
        f"To log in: {public_url}/login\n"
        f"If you forgot your password: {public_url}/forgot-password\n\n"
        "If this was not you, there is nothing you need to do.\n",
    )


def reset_password(to: str, name: str | None, public_url: str, token: str) -> Mail:
    return Mail(
        to,
        "Choose a new VIDYORA password",
        _hello(name) + "Open this link to choose a new password:\n\n"
        f"{public_url}/reset-password#{token}\n\n"
        "The link works once, for 1 hour. If you did not ask for this, ignore this email and "
        "your password stays the same.\n",
    )


def password_changed(to: str, name: str | None, public_url: str) -> Mail:
    return Mail(
        to,
        "Your VIDYORA password was changed",
        _hello(name) + "Your password was changed and every device was logged out.\n\n"
        f"If this was not you, choose a new password now: {public_url}/forgot-password\n",
    )


def account_deleted(to: str, name: str) -> Mail:
    return Mail(
        to,
        "Your VIDYORA account was deleted",
        f"Hello {name},\n\n"
        "Your account and everything in your profile have been deleted. "
        "This cannot be undone, and we will not email you again.\n\n"
        "You are welcome to create a new account at any time.\n",
    )
