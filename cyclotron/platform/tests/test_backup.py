"""Ports v1 tests/test_backup.py."""

import sqlite3
import tarfile
from datetime import datetime

from cyclotron.platform import _backup, api


def test_backup_has_database_and_ride_files_but_no_keys(data_dir):
    (data_dir / "fit" / "athlete_1").mkdir(parents=True)
    (data_dir / "fit" / "athlete_1" / "1.fit").write_bytes(b"fit")
    (data_dir / "encryption.key").write_text("secret")
    (data_dir / "tokens").mkdir()
    (data_dir / "tokens" / "athlete_1.json").write_text("{}")
    api.log(None, "account", "ok", "check")
    now = datetime(2026, 11, 27, 3, 0)
    assert not _backup.due(datetime(2026, 11, 27, 2, 59))
    assert _backup.due(now)
    path = api.backup_if_due(now)
    assert path.name == "cyclotron-2026-11-27.tar.gz"
    assert not _backup.due(datetime(2026, 11, 27, 23, 0))  # once a night
    with tarfile.open(path) as archive:
        names = archive.getnames()
        assert "cyclotron.db" in names and "fit/athlete_1/1.fit" in names
        assert not any(n.endswith(".key") or n.startswith("tokens") for n in names)
        archive.extract("cyclotron.db", data_dir / "restore", filter="data")
    copy = sqlite3.connect(data_dir / "restore" / "cyclotron.db")
    assert copy.execute("SELECT text FROM platform_events WHERE kind = 'account'").fetchone()[0] == "check"
    assert not list(api.backup_dir().glob("*.partial"))


def test_backup_keeps_newest_30(data_dir):
    api.backup_dir().mkdir(parents=True)
    for day in range(1, 32):
        (api.backup_dir() / f"cyclotron-2026-10-{day:02d}.tar.gz").write_bytes(b"x")
    _backup.make_backup(datetime(2026, 11, 1, 3, 0))
    kept = sorted(p.name for p in api.backup_dir().glob("cyclotron-*.tar.gz"))
    assert len(kept) == 30 and kept[-1] == "cyclotron-2026-11-01.tar.gz" and kept[0] == "cyclotron-2026-10-03.tar.gz"
