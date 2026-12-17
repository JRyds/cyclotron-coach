"""Tests for Part H: migration 0003 on an old DB, refused calls linked to package with totals, event log kind."""

import sqlite3
from pathlib import Path

from cyclotron.coach import _package, _schema, _store, api
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures
from cyclotron.platform import api as platform
from cyclotron.settings import api as settings

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


def test_migration_0003_on_old_database(tmp_path):
    db_file = tmp_path / "old.db"
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((MIGRATIONS / "0001_coach.sql").read_text(encoding="utf-8"))
    conn.executescript((MIGRATIONS / "0002_plan.sql").read_text(encoding="utf-8"))

    # Seed pre-0003 rows (no package_id / refused columns on coach_calls yet)
    conn.execute(
        "INSERT INTO coach_threads (athlete_id, kind, created_utc) VALUES (1, 'general', '2026-01-05T09:00:00Z')"
    )
    conn.execute(
        "INSERT INTO coach_packages (athlete_id, sections_json, rendered_text, sha256, built_utc) "
        "VALUES (1, '{}', 'raw', 'abc', '2026-01-05T09:00:00Z')"
    )
    conn.execute(
        "INSERT INTO coach_calls (athlete_id, kind, model, effort, input_tokens, output_tokens, started_utc) "
        "VALUES (1, 'chat', 'claude-opus-5-5', 'medium', 1000, 200, '2026-01-05T09:00:00Z')"
    )
    conn.execute(
        "INSERT INTO coach_messages (thread_id, athlete_id, role, kind, text, package_id, call_id, created_utc) "
        "VALUES (1, 1, 'coach', 'chat', 'Hello', 1, 1, '2026-01-05T09:00:01Z')"
    )
    conn.commit()

    # Apply migration 0003
    conn.executescript((MIGRATIONS / "0003_call_package.sql").read_text(encoding="utf-8"))
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    row = conn.execute("SELECT package_id, refused FROM coach_calls WHERE id = 1").fetchone()
    assert row["package_id"] is None and row["refused"] == 0
    conn.close()


def test_refused_call_linked_to_package_with_totals_and_event_log_names_kind(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    # First try refused by voice check ("you decide"); second try clean and accepted
    fake.replies = [
        _schema.Reply(text="You decide what to ride.", figures=[]),
        _schema.Reply(text="Keep tomorrow easy to stay fresh.", figures=[]),
    ]
    tid = api.chat(1, "plan next week", kind="plan")

    # Event log names the call kind ("Coach plan reply refused"), not the stage ("chat")
    events = platform.recent(1)
    refusal_msgs = [e["text"] for e in events if "reply refused" in e["text"]]
    assert any(m.startswith("Coach plan reply refused (try 1):") for m in refusal_msgs)
    assert not any("Coach chat reply refused" in m for m in refusal_msgs)

    # What the coach saw lists BOTH calls, marks the first refused, and computes Opus 5.5 cost
    msgs = _store.messages(1, tid)
    coach_msg = next(m for m in msgs if m["role"] == "coach")
    saw = api.what_the_coach_saw(1, coach_msg["package_id"])
    assert len(saw["calls"]) == 2
    assert saw["calls"][0]["refused"] == 1
    assert saw["calls"][1]["refused"] == 0
    # Fake usage per call: input=10, output=5 -> 2 calls: 20 in, 10 out
    assert saw["totals"]["input_tokens"] == 20
    assert saw["totals"]["output_tokens"] == 10
    assert saw["totals"]["cost_text"] == "about $0.00"

    # Verify exact Opus 5.5 pricing math: 1M in ($4) + 1M out ($20) + 1M read ($0.20) + 1M write ($5) = $29.20
    with platform.connect() as conn:
        conn.execute(
            "UPDATE coach_calls SET input_tokens = 1000000, output_tokens = 1000000, "
            "cache_read_tokens = 1000000, cache_write_tokens = 1000000 WHERE id = ?",
            (saw["calls"][0]["id"],),
        )
        conn.execute(
            "UPDATE coach_calls SET input_tokens = 0, output_tokens = 0, "
            "cache_read_tokens = 0, cache_write_tokens = 0 WHERE id = ?",
            (saw["calls"][1]["id"],),
        )
    saw_priced = api.what_the_coach_saw(1, coach_msg["package_id"])
    assert saw_priced["totals"]["cost_text"] == "about $29.20"

    # Non-Opus-5-5 model -> no cost_text
    settings.set("coach_model", "claude-sonnet-5-5")
    with platform.connect() as conn:
        conn.execute("UPDATE coach_calls SET model = 'claude-sonnet-5-5'")
    saw_other = api.what_the_coach_saw(1, coach_msg["package_id"])
    assert saw_other["totals"]["cost_text"] is None


def test_double_refusal_logs_kind_and_token_total(fake, ride, monkeypatch):  # noqa: F811
    import pytest

    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    bad = _schema.Reply(text="You decide what to ride.", figures=[])
    fake.replies = [bad, bad]
    with pytest.raises(api.CoachError):
        api.chat(1, "plan next week", kind="plan")
    events = platform.recent(1)
    token_lines = [e["text"] for e in events if "call failed after 2 tries:" in e["text"]]
    assert len(token_lines) == 1
    assert token_lines[0] == (
        "Coach plan call failed after 2 tries: 230 tokens (20 in, 0 cache read, 200 cache write, 10 out)"
    )
