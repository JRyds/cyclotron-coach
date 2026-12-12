"""The one table test (D3 section 1.3): checked on a database built from every module's migrations."""

import re
import sqlite3
from pathlib import Path

from cyclotron.platform import api

PACKAGE = Path(__file__).resolve().parent.parent / "cyclotron"
SHARED = {"platform_migrations", "platform_events", "settings_values", "accounts_users", "flags_rules"}


def tables() -> dict[str, str]:
    conn = sqlite3.connect(api.data_path() / "cyclotron.db")
    rows = conn.execute("SELECT name, sql FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")
    return dict(rows.fetchall())


def owners() -> dict[str, str]:
    """Each table and the module whose migrations create it."""
    found = {}
    for sql_file in PACKAGE.glob("*/migrations/*.sql"):
        for name in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)", sql_file.read_text(), re.I):
            found[name] = sql_file.parent.parent.name
    return found


def test_tables_are_named_for_their_module():
    wrong = [f"{name} (made by {module})" for name, module in owners().items() if not name.startswith(module + "_")]
    assert wrong == []


def test_no_module_names_another_modules_table():
    names = owners()
    found = []
    for path in PACKAGE.rglob("*.py"):
        module = path.relative_to(PACKAGE).parts[0]
        text = path.read_text(encoding="utf-8")
        found += [
            f"{path.relative_to(PACKAGE)} names {t}"
            for t, m in names.items()
            if m != module and re.search(rf"\b{t}\b", text)
        ]
    assert found == []


def test_athlete_tables_carry_athlete_id():
    conn = sqlite3.connect(api.data_path() / "cyclotron.db")
    missing = []
    for name in tables():
        if name in SHARED:
            continue
        columns = {row[1]: row for row in conn.execute(f'PRAGMA table_info("{name}")')}
        column = columns.get("athlete_id")
        if column is None or column[2].upper() != "INTEGER" or not (column[3] or column[5]):
            missing.append(name)
    assert missing == []


def test_every_table_is_strict():
    loose = [n for n, sql in tables().items() if not sql.rstrip().upper().endswith(("STRICT", "STRICT, WITHOUT ROWID"))]
    assert loose == []
