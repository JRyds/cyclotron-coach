"""Per-athlete state, run records and locks. One process (D3 section 8), so in-memory locks are enough."""

import threading
from contextlib import contextmanager

from cyclotron.platform import api as platform

_locks: dict[int, threading.Lock] = {}
_guard = threading.Lock()


def lock(athlete_id: int) -> threading.Lock:
    with _guard:
        return _locks.setdefault(athlete_id, threading.Lock())


def is_syncing(athlete_id: int) -> bool:
    return lock(athlete_id).locked()


def state(athlete_id: int) -> dict:
    with platform.connect() as conn:
        conn.execute("INSERT INTO sync_state (athlete_id) VALUES (?) ON CONFLICT DO NOTHING", (athlete_id,))
        return dict(conn.execute("SELECT * FROM sync_state WHERE athlete_id = ?", (athlete_id,)).fetchone())


def set_state(athlete_id: int, **values) -> None:
    state(athlete_id)
    with platform.connect() as conn:
        for key, value in values.items():
            conn.execute(f"UPDATE sync_state SET {key} = ? WHERE athlete_id = ?", (value, athlete_id))


@contextmanager
def run(athlete_id: int, kind: str):
    """Records a run; the body sets note['text']. A failure is recorded and logged, never raised (v1)."""
    with platform.connect() as conn:
        run_id = conn.execute("INSERT INTO sync_runs (athlete_id, kind, started_utc) VALUES (?, ?, ?)",
                              (athlete_id, kind, platform.utc_now())).lastrowid  # fmt: skip
    note = {"text": None, "ok": True}
    try:
        yield note
    except Exception as exc:  # one athlete's failure never stops the app
        note["ok"], note["text"] = False, f"{type(exc).__name__}: {exc}"
        platform.log(athlete_id, "health" if kind == "health" else "activities", "error", note["text"], "sync")
    with platform.connect() as conn:
        conn.execute("UPDATE sync_runs SET finished_utc = ?, result = ?, text = ? WHERE id = ?",
                     (platform.utc_now(), "ok" if note["ok"] else "failed", note["text"], run_id))  # fmt: skip
