"""Coach migration 0002_plan.sql: preserves all rows/ids/indexes, adds plan & superseded, refuses older code."""

import sqlite3
from datetime import date

import pytest

from cyclotron.platform import _migrations as m

DAY = date(2026, 12, 16)
OLD_KINDS = ("activity", "general", "onboarding", "weekly", "flag", "break")
ACTION_KINDS = ("coach_profile", "test", "intensity_mix", "break")
ACTION_STATUSES = ("open", "accepted", "declined")


def _steps_up_to(max_coach_step: int) -> list[m.Step]:
    return [
        s
        for s in m.all_steps()
        if s.module in ("platform", "coach") and (s.module != "coach" or s.number <= max_coach_step)
    ]


def _seed_step1(conn: sqlite3.Connection) -> dict[str, list[tuple]]:
    ts = "2026-12-15T10:00:00Z"
    for i, kind in enumerate(OLD_KINDS, start=10):
        aid = 100 if kind == "activity" else None
        conn.execute(
            "INSERT INTO coach_threads (id, athlete_id, kind, activity_id, created_utc) VALUES (?, ?, ?, ?, ?)",
            (i, 1, kind, aid, ts),
        )
    conn.execute(
        "INSERT INTO coach_packages (id, athlete_id, sections_json, rendered_text, sha256, built_utc) "
        "VALUES (20, 1, '{}', 'pkg', 'abc', ?)",
        (ts,),
    )
    conn.execute(
        "INSERT INTO coach_calls (id, athlete_id, kind, model, effort, started_utc) "
        "VALUES (30, 1, 'note', 'claude-opus-5-5', 'high', ?)",
        (ts,),
    )
    for idx, thread_id in enumerate(range(10, 10 + len(OLD_KINDS)), start=40):
        conn.execute(
            "INSERT INTO coach_messages (id, thread_id, athlete_id, role, kind, text, package_id, call_id, created_utc) "
            "VALUES (?, ?, 1, 'coach', 'chat', ?, 20, 30, ?)",
            (idx, thread_id, f"msg-{idx}", ts),
        )
    action_id = 50
    for kind in ACTION_KINDS:
        for status in ACTION_STATUSES:
            decided = ts if status != "open" else None
            conn.execute(
                "INSERT INTO coach_actions (id, athlete_id, message_id, kind, proposal_json, status, decided_utc) "
                "VALUES (?, 1, 40, ?, ?, ?, ?)",
                (action_id, kind, f'{{"summary":"{kind}-{status}"}}', status, decided),
            )
            action_id += 1
    conn.commit()
    return {
        table: conn.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()
        for table in ("coach_threads", "coach_packages", "coach_calls", "coach_messages", "coach_actions")
    }


def test_coach_migration_0002_preserves_data_and_enables_plan_and_superseded(tmp_path):
    db, backups = tmp_path / "coach_mig.db", tmp_path / "mig_backups"
    old_steps = _steps_up_to(1)
    assert [(s.module, s.number) for s in m.run(db, backups, old_steps, DAY)] == [("platform", 1), ("coach", 1)]

    conn = sqlite3.connect(db)
    conn.execute("PRAGMA foreign_keys = ON")
    before = _seed_step1(conn)
    conn.close()

    new_steps = _steps_up_to(2)
    ran = m.run(db, backups, new_steps, DAY)
    assert [(s.module, s.number) for s in ran] == [("coach", 2)]

    conn = sqlite3.connect(db)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        for table, expected in before.items():
            assert conn.execute(f"SELECT * FROM {table} ORDER BY id").fetchall() == expected

        # Plan thread, plan action, and superseded status now work.
        ts = "2026-12-16T10:00:00Z"
        conn.execute("INSERT INTO coach_threads (id, athlete_id, kind, created_utc) VALUES (99, 1, 'plan', ?)", (ts,))
        conn.execute(
            "INSERT INTO coach_messages (id, thread_id, athlete_id, role, kind, text, created_utc) "
            "VALUES (99, 99, 1, 'coach', 'chat', 'plan', ?)",
            (ts,),
        )
        conn.execute(
            "INSERT INTO coach_actions (id, athlete_id, message_id, kind, proposal_json, status, decided_utc) "
            "VALUES (99, 1, 99, 'plan', '{\"summary\":\"Week plan\"}', 'superseded', ?)",
            (ts,),
        )

        # Unique index coach_threads_one_per_activity still stops a second activity thread for activity 100.
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO coach_threads (athlete_id, kind, activity_id, created_utc) VALUES (1, 'activity', 100, ?)",
                (ts,),
            )

        # Foreign keys from coach_messages and coach_actions are intact and clean.
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO coach_messages (thread_id, athlete_id, role, kind, text, created_utc) "
                "VALUES (99999, 1, 'coach', 'chat', 'bad', ?)",
                (ts,),
            )
    finally:
        conn.close()

    # An older code image that only knows coach step 1 refuses the migrated database.
    with pytest.raises(m.MigrationError, match="doesn't know"):
        m.run(db, backups, old_steps, DAY)
