"""Shared admin settings: the Anthropic key (encrypted), the coach model and efforts per call kind."""

from cyclotron.platform import api as platform

SECRET_KEYS = frozenset({"anthropic_key"})


def get(key: str, default: str | None = None) -> str | None:
    with platform.connect() as conn:
        row = conn.execute("SELECT value, value_encrypted FROM settings_values WHERE key = ?", (key,)).fetchone()
    if row is None:
        return default
    if row["value_encrypted"] is not None:
        return platform.decrypt(row["value_encrypted"])
    return row["value"]


def set(key: str, value: str | None) -> None:  # noqa: A001 - the interface name D3 gives
    with platform.connect() as conn:
        if value is None:
            conn.execute("DELETE FROM settings_values WHERE key = ?", (key,))
            return
        plain, secret = (None, platform.encrypt(value)) if key in SECRET_KEYS else (value, None)
        conn.execute(
            "INSERT INTO settings_values (key, value, value_encrypted, updated_utc) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (key) DO UPDATE SET value = excluded.value, value_encrypted = excluded.value_encrypted, "
            "updated_utc = excluded.updated_utc",
            (key, plain, secret, platform.utc_now()),
        )
