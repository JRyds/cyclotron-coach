"""The migration runner. Ports the parts of v1 tests/test_migrations.py that apply to per-module steps
(v1's baseline adoption is not carried: v2 starts with an empty database)."""

import sqlite3
from datetime import date

import pytest

from cyclotron.platform import _migrations as m

DAY = date(2026, 12, 10)


def steps(tmp_path, **modules):
    """A package folder with made-up modules, each holding the given migration files."""
    package = tmp_path / "pkg"
    (package / "platform" / "migrations").mkdir(parents=True)
    (package / "platform" / "migrations" / "0001_platform.sql").write_text(
        (m.PACKAGE / "platform" / "migrations" / "0001_platform.sql").read_text()
    )
    for name, files in modules.items():
        (package / name / "migrations").mkdir(parents=True)
        for file_name, text in files.items():
            (package / name / "migrations" / file_name).write_text(text)
    return m.all_steps(package)


def test_fresh_install_runs_every_step_without_a_backup(tmp_path):
    db, backups = tmp_path / "new.db", tmp_path / "backups"
    found = steps(tmp_path, alpha={"0001_a.sql": "CREATE TABLE alpha_x (id INTEGER PRIMARY KEY) STRICT;"})
    assert [(s.module, s.number) for s in m.run(db, backups, found, DAY)] == [("platform", 1), ("alpha", 1)]
    conn = sqlite3.connect(db)
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert not backups.exists()  # nothing to lose yet
    assert m.run(db, backups, found, DAY) == []  # running again changes nothing


def test_later_step_backs_up_first(tmp_path):
    db, backups = tmp_path / "db", tmp_path / "backups"
    first = {"0001_a.sql": "CREATE TABLE alpha_x (id INTEGER PRIMARY KEY) STRICT;"}
    m.run(db, backups, steps(tmp_path, alpha=first), DAY)
    later = dict(first, **{"0002_b.sql": "ALTER TABLE alpha_x ADD COLUMN note TEXT;"})
    ran = m.run(db, backups, steps(tmp_path / "2", alpha=later), DAY)
    assert [s.number for s in ran] == [2]
    assert (backups / "pre-migration-2026-12-10.db").exists()


def test_newer_database_is_refused(tmp_path):
    db, backups = tmp_path / "db", tmp_path / "backups"
    m.run(db, backups, steps(tmp_path, alpha={"0001_a.sql": "CREATE TABLE alpha_x (id INTEGER) STRICT;"}), DAY)
    with pytest.raises(m.MigrationError, match="doesn't know"):
        m.run(db, backups, steps(tmp_path / "old"), DAY)


def test_failed_step_rolls_back(tmp_path):
    db, backups = tmp_path / "db", tmp_path / "backups"
    bad = {"0001_a.sql": "CREATE TABLE alpha_x (id INTEGER) STRICT;\nINSERT INTO nowhere VALUES (1);"}
    with pytest.raises(sqlite3.OperationalError):
        m.run(db, backups, steps(tmp_path, alpha=bad), DAY)
    conn = sqlite3.connect(db)
    assert "alpha_x" not in m.user_tables(conn)
    assert m.applied(conn) == {("platform", 1)}


def test_broken_links_roll_the_step_back(tmp_path):
    db, backups = tmp_path / "db", tmp_path / "backups"
    sql = (
        "CREATE TABLE alpha_p (id INTEGER PRIMARY KEY) STRICT;\n"
        "CREATE TABLE alpha_c (id INTEGER PRIMARY KEY, p INTEGER REFERENCES alpha_p (id)) STRICT;\n"
        "INSERT INTO alpha_c VALUES (1, 99);"
    )
    with pytest.raises(m.MigrationError, match="broken link"):
        m.run(db, backups, steps(tmp_path, alpha={"0001_a.sql": sql}), DAY)


def test_gaps_in_numbers_are_refused(tmp_path):
    with pytest.raises(m.MigrationError, match="no gaps"):
        steps(tmp_path, alpha={"0002_b.sql": "SELECT 1;"})


def test_semicolons_in_comments_and_strings_split_right():
    assert len(m.statements("-- a; b\nCREATE TABLE t (x TEXT DEFAULT 'a;b');\nSELECT 1;")) == 2
