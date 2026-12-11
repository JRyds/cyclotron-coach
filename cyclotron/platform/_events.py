"""The event log every module writes to (v1 db.log and the event kinds of v1 migration 0002)."""

from cyclotron.platform._db import connect, utc_now

EVENT_KINDS = [
    "account",
    "activities",
    "background",
    "backup",
    "coach",
    "database",
    "health",
    "history",
    "page",
    "processing",
]
LEVELS = ("ok", "warning", "error")


def log(athlete_id: int | None, kind: str, level: str, text: str, module: str = "") -> None:
    """Add an entry. Unknown kinds and levels are a programming error."""
    if kind not in EVENT_KINDS:
        raise ValueError(f"Unknown event kind {kind!r}")
    if level not in LEVELS:
        raise ValueError(f"Unknown event level {level!r}")
    with connect() as conn:
        conn.execute(
            "INSERT INTO platform_events (athlete_id, module, kind, level, text, utc) VALUES (?, ?, ?, ?, ?, ?)",
            (athlete_id, module, kind, level, text[:2000], utc_now()),
        )


def recent(athlete_id: int | None, limit: int = 100) -> list[dict]:
    """The newest entries for one athlete (or the shared ones when athlete_id is None)."""
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM platform_events WHERE athlete_id IS ? ORDER BY id DESC LIMIT ?", (athlete_id, limit)
        ).fetchall()
    return [dict(row) for row in rows]
