"""Shared test set-up: every test gets its own data folder with a freshly migrated database."""

import shutil
import sqlite3

import pytest


@pytest.fixture(scope="session")
def _db_template(tmp_path_factory):
    """Migrate one database per test run and copy it for each test."""
    from cyclotron.platform import _migrations

    folder = tmp_path_factory.mktemp("db_template")
    db_file = folder / "cyclotron.db"
    _migrations.run(db_file, folder / "backups")
    conn = sqlite3.connect(db_file)
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    return db_file


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch, _db_template):
    monkeypatch.setenv("CYCLOTRON_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TZ", "Europe/Madrid")
    shutil.copy2(_db_template, tmp_path / "cyclotron.db")
    return tmp_path
