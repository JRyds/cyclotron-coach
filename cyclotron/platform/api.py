"""platform: the data folder, the SQLite connection, migrations, encryption, the event log and backups.

Every other module reaches the database and the data folder only through these functions.
"""

from cyclotron.platform._backup import backup_if_due
from cyclotron.platform._crypto import decrypt, encrypt, session_secret
from cyclotron.platform._db import connect, utc_now, utc_text
from cyclotron.platform._events import EVENT_KINDS, log, recent
from cyclotron.platform._migrations import MigrationError, run as _run
from cyclotron.platform._paths import backup_dir, data_path, data_writable, db_path, local_tz, now_local

VERSION = "2.0.4"  # shown in Settings; pyproject.toml carries the same

__all__ = [
    "EVENT_KINDS",
    "VERSION",
    "MigrationError",
    "backup_if_due",
    "connect",
    "data_path",
    "data_writable",
    "decrypt",
    "encrypt",
    "local_tz",
    "log",
    "migrate_all",
    "now_local",
    "recent",
    "session_secret",
    "utc_now",
    "utc_text",
]


def migrate_all() -> int:
    """Bring every module's tables up to date. Returns how many steps ran; logs it when a database
    that already held data was changed."""
    data_path().mkdir(parents=True, exist_ok=True)
    ran = _run(db_path(), backup_dir())
    if ran:
        names = ", ".join(f"{s.module} {s.number:04d}" for s in ran)
        log(None, "database", "ok", f"Database updated: {names}", "platform")
    return len(ran)
