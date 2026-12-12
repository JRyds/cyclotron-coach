"""accounts: logins, password hashes, the admin flag and v1's lock-out. The account id is the athlete id."""

from cyclotron.accounts._users import (
    LOCK_MINUTES,
    MAX_FAILED_LOGINS,
    SignIn,
    change_password,
    count,
    create,
    disable,
    one_time_password,
    reset,
    user,
    users,
    verify,
)

__all__ = [
    "LOCK_MINUTES",
    "MAX_FAILED_LOGINS",
    "SignIn",
    "change_password",
    "count",
    "create",
    "disable",
    "is_admin",
    "one_time_password",
    "reset",
    "user",
    "users",
    "verify",
]


def is_admin(user_id: int) -> bool:
    found = user(user_id)
    return bool(found and found["is_admin"] and not found["disabled"])
