"""Nightly backups (v1 backup.py, agreed with JP 26 Nov).

From 03:00 server time one archive is written to backups/: cyclotron-YYYY-MM-DD.tar.gz holding a
consistent copy of cyclotron.db and fit/. The newest 30 are kept. If the server was off at 03:00, the
archive is made as soon as it's back. Keys and tokens are never included.
"""

import sqlite3
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path

from cyclotron.platform._db import open_connection
from cyclotron.platform._events import log
from cyclotron.platform._paths import backup_dir, data_path, now_local

BACKUP_HOUR = 3
KEEP = 30
PREFIX = "cyclotron-"
SUFFIX = ".tar.gz"


def archive_for(day) -> Path:
    return backup_dir() / f"{PREFIX}{day.isoformat()}{SUFFIX}"


def due(now: datetime) -> bool:
    """True from 03:00 until tonight's archive exists."""
    return now.hour >= BACKUP_HOUR and not archive_for(now.date()).exists()


def make_backup(now: datetime | None = None) -> Path:
    now = now or now_local()
    target = archive_for(now.date())
    backup_dir().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=backup_dir()) as work:
        db_copy = Path(work) / "cyclotron.db"
        source, dest = open_connection(), sqlite3.connect(db_copy)
        try:
            source.backup(dest)
        finally:
            dest.close()
            source.close()
        partial = Path(work) / (target.name + ".partial")
        with tarfile.open(partial, "w:gz") as archive:
            archive.add(db_copy, arcname="cyclotron.db")
            fit = data_path() / "fit"
            if fit.exists():
                archive.add(fit, arcname="fit")
        partial.replace(target)  # renamed into place only when complete
    removed = prune()
    size_mb = target.stat().st_size / 1_000_000
    extra = f", {removed} older removed" if removed else ""
    log(None, "backup", "ok", f"Backup {target.name} written ({size_mb:.1f} MB){extra}", "platform")
    return target


def prune() -> int:
    archives = sorted(backup_dir().glob(f"{PREFIX}*{SUFFIX}"))
    old = archives[:-KEEP] if len(archives) > KEEP else []
    for path in old:
        path.unlink()
    return len(old)


def backup_if_due(now: datetime | None = None) -> Path | None:
    now = now or now_local()
    return make_backup(now) if due(now) else None
