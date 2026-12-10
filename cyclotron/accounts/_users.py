"""Accounts and sign-in with v1's lock-out: 5 wrong passwords in a row lock the username for 15 minutes
(v1 routes/accounts.py, JP 26 Nov). There is no sign-up: the admin creates accounts (D3 section 4)."""

import secrets
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from cyclotron.accounts import _passwords
from cyclotron.platform import api as platform

MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 15
MIN_PASSWORD = 8  # v1 routes/accounts.py sign-up rule


@dataclass(frozen=True)
class SignIn:
    """The result of a sign-in: the account id, or why it was refused."""

    user_id: int | None
    refused: str | None = None
    locked_until_utc: str | None = None
    must_change_password: bool = False


def one_time_password() -> str:
    return secrets.token_urlsafe(9)


def create(username: str, password: str, is_admin: bool = False) -> int:
    username = username.strip()
    if not username:
        raise ValueError("A username is needed")
    try:
        with platform.connect() as conn:
            cursor = conn.execute(
                "INSERT INTO accounts_users (username, password_hash, is_admin, created_utc) VALUES (?, ?, ?, ?)",
                (username, _passwords.hash_password(password), int(is_admin), platform.utc_now()),
            )
    except sqlite3.IntegrityError as error:
        raise ValueError(f"The username {username} is taken") from error
    platform.log(cursor.lastrowid, "account", "ok", f"Account {username} created", "accounts")
    return cursor.lastrowid


def count() -> int:
    with platform.connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM accounts_users").fetchone()[0]


def verify(username: str, password: str, now: datetime | None = None) -> SignIn:
    now = now or datetime.now(UTC)
    with platform.connect() as conn:
        row = conn.execute("SELECT * FROM accounts_users WHERE username = ?", (username.strip(),)).fetchone()
    if row is not None and row["locked_until_utc"] and datetime.fromisoformat(row["locked_until_utc"]) > now:
        return SignIn(None, "locked", row["locked_until_utc"])
    if row is None or row["disabled"] or not _passwords.verify_password(password, row["password_hash"]):
        if row is not None and not row["disabled"]:
            _count_failure(row, now)
        return SignIn(None, "wrong")
    with platform.connect() as conn:
        conn.execute("UPDATE accounts_users SET failed_logins = 0, locked_until_utc = NULL WHERE id = ?", (row["id"],))
    return SignIn(row["id"], must_change_password=bool(row["must_change_password"]))


def _count_failure(row, now: datetime) -> None:
    failed = row["failed_logins"] + 1
    locked = platform.utc_text(now + timedelta(minutes=LOCK_MINUTES)) if failed >= MAX_FAILED_LOGINS else None
    with platform.connect() as conn:
        conn.execute(
            "UPDATE accounts_users SET failed_logins = ?, locked_until_utc = ? WHERE id = ?",
            (0 if locked else failed, locked, row["id"]),
        )
    if locked:
        text = f"Login locked for {LOCK_MINUTES} minutes after {failed} wrong passwords"
        platform.log(row["id"], "account", "warning", text, "accounts")


def change_password(user_id: int, old: str, new: str) -> bool:
    if len(new) < MIN_PASSWORD:
        raise ValueError(f"A password needs at least {MIN_PASSWORD} characters")
    with platform.connect() as conn:
        row = conn.execute("SELECT password_hash FROM accounts_users WHERE id = ?", (user_id,)).fetchone()
        if row is None or not _passwords.verify_password(old, row["password_hash"]):
            return False
        conn.execute(
            "UPDATE accounts_users SET password_hash = ?, must_change_password = 0 WHERE id = ?",
            (_passwords.hash_password(new), user_id),
        )
    return True


def reset(user_id: int) -> str:
    """Give an account a new one-time password (admin). Returns it to show once."""
    password = one_time_password()
    with platform.connect() as conn:
        conn.execute(
            "UPDATE accounts_users SET password_hash = ?, must_change_password = 1, failed_logins = 0, "
            "locked_until_utc = NULL WHERE id = ?",
            (_passwords.hash_password(password), user_id),
        )
    return password


def disable(user_id: int, disabled: bool = True) -> None:
    with platform.connect() as conn:
        conn.execute("UPDATE accounts_users SET disabled = ? WHERE id = ?", (int(disabled), user_id))


def user(user_id: int) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT id, username, is_admin, must_change_password, disabled, created_utc FROM accounts_users "
            "WHERE id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def users() -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute("SELECT id, username, is_admin, disabled FROM accounts_users ORDER BY id").fetchall()
    return [dict(r) for r in rows]
