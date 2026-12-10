"""Encryption of stored secrets and the cookie-signing secret (v1 security.py).

Both secrets are made on first use and kept in the data folder, never in the code or the image.
"""

import os
import secrets
from collections.abc import Callable

from cryptography.fernet import Fernet, InvalidToken

from cyclotron.platform._paths import data_path


def _read_or_create(name: str, make: Callable[[], bytes]) -> bytes:
    path = data_path() / name
    if path.exists():
        return path.read_bytes().strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    value = make()
    path.write_bytes(value)
    os.chmod(path, 0o600)
    return value


def session_secret() -> str:
    """The cookie signing secret."""
    return _read_or_create("session.key", lambda: secrets.token_hex(32).encode()).decode()


def _fernet() -> Fernet:
    return Fernet(_read_or_create("encryption.key", Fernet.generate_key))


def encrypt(text: str) -> str:
    return _fernet().encrypt(text.encode()).decode()


def decrypt(token: str) -> str | None:
    """The text, or None when the server's key can't decrypt it."""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        return None
