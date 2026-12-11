"""Where the app keeps its data, and the server's clock. /data inside the container (v1 config.py)."""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def data_path() -> Path:
    """The data folder: database, FIT files, tokens, backups and the two key files."""
    return Path(os.environ.get("CYCLOTRON_DATA_DIR", "/data"))


def backup_dir() -> Path:
    """Nightly archives and the copies made before a migration."""
    return data_path() / "backups"


def db_path() -> Path:
    return data_path() / "cyclotron.db"


def local_tz() -> ZoneInfo:
    """The server's time zone (TZ, default Europe/Madrid as v1). Used only for the nightly backup;
    everything about an athlete uses the athlete's own time zone."""
    return ZoneInfo(os.environ.get("TZ", "Europe/Madrid"))


def now_local() -> datetime:
    return datetime.now(local_tz())


def data_writable() -> bool:
    """Whether the data folder can be written to (v1 web.data_dir_writable), for Home's storage warning."""
    try:
        probe = data_path() / ".write-check"
        probe.write_text("ok")
        probe.unlink()
        return True
    except OSError:
        return False
