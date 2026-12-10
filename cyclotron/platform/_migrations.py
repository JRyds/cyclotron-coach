"""Each module's migrations, run at start before anything else (v1 app/migrations, per module in v2).

A module keeps numbered steps in its own migrations/ folder: NNNN_short_name.sql. platform_migrations
records (module, number) for each step run. v1's rules are kept:

1. SQLite must be 3.38.0 or newer, or nothing runs.
2. A database holding a step this code doesn't have is refused, so an older image can't damage it.
3. Before any step runs on a database that holds tables, a copy is written to
   backups/pre-migration-<date>.db with SQLite's backup API and checked with PRAGMA integrity_check.
   No clean copy, no migration. These copies are kept.
4. Each step runs in its own transaction with PRAGMA foreign_key_check before the commit. Any error
   rolls the step back and stops.

Modules have no foreign keys between them, so platform runs first and the rest in name order.
"""

import re
import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from cyclotron.platform._db import utc_now

MIN_SQLITE = (3, 38, 0)
FOLDER = "migrations"
FILE_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")
PACKAGE = Path(__file__).resolve().parent.parent


class MigrationError(RuntimeError):
    """A migration can't or mustn't run. The database is left as it was."""


@dataclass(frozen=True)
class Step:
    module: str
    number: int
    path: Path


def module_steps(folder: Path, module: str) -> list[Step]:
    """One module's steps in order. Numbers must run 1, 2, 3... with no gaps or repeats."""
    found = []
    for path in sorted(folder.iterdir()) if folder.exists() else []:
        match = FILE_NAME.match(path.name)
        if match:
            found.append(Step(module, int(match.group(1)), path))
    numbers = [s.number for s in found]
    if numbers != list(range(1, len(found) + 1)):
        raise MigrationError(f"{module}: migration files must be numbered 1, 2, 3... with no gaps; found {numbers}")
    return found


def all_steps(package: Path = PACKAGE) -> list[Step]:
    """Every module's steps: platform first, then the other modules in name order."""
    modules = sorted(p.name for p in package.iterdir() if (p / FOLDER).is_dir())
    modules.sort(key=lambda name: name != "platform")
    return [step for name in modules for step in module_steps(package / name / FOLDER, name)]


def statements(sql: str) -> list[str]:
    """Split a SQL file into single statements with SQLite's own complete-statement check."""
    found, buffer = [], ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            found.append(buffer.strip())
            buffer = ""
    rest = "\n".join(line for line in buffer.splitlines() if not line.strip().startswith("--")).strip()
    if rest:
        raise MigrationError(f"Unfinished SQL statement at the end of the file: {rest[:80]}")
    return found


def user_tables(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("SELECT name FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    return sorted(row[0] for row in rows)


def applied(conn: sqlite3.Connection) -> set[tuple[str, int]]:
    if "platform_migrations" not in user_tables(conn):
        return set()
    return {(row[0], row[1]) for row in conn.execute("SELECT module, number FROM platform_migrations")}


def run(db_file: Path, backup_dir: Path, steps: list[Step] | None = None, today: date | None = None) -> list[Step]:
    """Run every step not yet applied. Returns the steps run; writes a checked backup first if the
    database already holds tables."""
    if sqlite3.sqlite_version_info < MIN_SQLITE:
        raise MigrationError(f"SQLite {sqlite3.sqlite_version} is too old; CycloTron needs 3.38.0 or newer")
    steps = all_steps() if steps is None else steps
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_file, isolation_level=None, timeout=30)
    try:
        conn.execute("PRAGMA journal_mode = WAL")
        done = applied(conn)
        unknown = sorted(done - {(s.module, s.number) for s in steps})
        if unknown:
            raise MigrationError(
                f"The database has steps this CycloTron doesn't know ({unknown}). "
                "Install the newer image again, or restore a backup made for this version."
            )
        pending = [s for s in steps if (s.module, s.number) not in done]
        if pending and user_tables(conn):
            write_backup(conn, backup_dir, today or date.today())
        for step in pending:
            apply(conn, step)
        return pending
    finally:
        conn.close()


def write_backup(conn: sqlite3.Connection, backup_dir: Path, day: date) -> Path:
    """Copy the database before migrating it, and check the copy."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    stem = f"pre-migration-{day.isoformat()}"
    target, n = backup_dir / f"{stem}.db", 2
    while target.exists():  # a second run on the same day never overwrites the first copy
        target, n = backup_dir / f"{stem}-{n}.db", n + 1
    partial = target.with_name(target.name + ".partial")
    dest = sqlite3.connect(partial)
    try:
        conn.backup(dest)
        dest.execute("PRAGMA journal_mode = DELETE")
        result = "; ".join(row[0] for row in dest.execute("PRAGMA integrity_check"))
    finally:
        dest.close()
    if result != "ok":
        partial.unlink(missing_ok=True)
        raise MigrationError(f"The backup before migrating failed its check ({result}); nothing was migrated")
    partial.replace(target)
    return target


def apply(conn: sqlite3.Connection, step: Step) -> None:
    """Run one step in one transaction and record it, or roll it all back."""
    sql = statements(step.path.read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = OFF")  # outside the transaction: inside one it's ignored
    try:
        conn.execute("BEGIN IMMEDIATE")
        try:
            for statement in sql:
                conn.execute(statement)
            broken = conn.execute("PRAGMA foreign_key_check").fetchall()
            if broken:
                raise MigrationError(f"{step.module} {step.path.name} left {len(broken)} broken link(s); rolled back")
            conn.execute(
                "INSERT INTO platform_migrations (module, number, applied_utc) VALUES (?, ?, ?)",
                (step.module, step.number, utc_now()),
            )
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")
