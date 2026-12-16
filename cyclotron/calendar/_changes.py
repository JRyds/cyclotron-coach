"""Plan change log (calendar_changes): records every accepted plan change for Milestone 3 (coach) and Milestone 4 (dispatch)."""

import sqlite3

from cyclotron.platform import api as platform


def record(
    conn: sqlite3.Connection,
    athlete_id: int,
    session_id: int,
    change: str,
    source: str,
    via: str,
    *,
    from_date: str | None = None,
    to_date: str | None = None,
    from_version_id: int | None = None,
    to_version_id: int | None = None,
    coach_action_id: int | None = None,
    created_utc: str | None = None,
) -> int:
    """Append one change row inside the caller's transaction."""
    now = created_utc or platform.utc_now()
    return conn.execute(
        "INSERT INTO calendar_changes (athlete_id, session_id, change, source, via, coach_action_id, "
        "from_date, to_date, from_version_id, to_version_id, created_utc) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            athlete_id,
            session_id,
            change,
            source,
            via,
            coach_action_id,
            from_date,
            to_date,
            from_version_id,
            to_version_id,
            now,
        ),
    ).lastrowid


def changes(athlete_id: int, after_id: int = 0) -> list[dict]:
    """Plan changes for an athlete after a given change id, oldest first (for Milestone 4 dispatch)."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM calendar_changes WHERE athlete_id = ? AND id > ? ORDER BY id",
            (athlete_id, after_id),
        ).fetchall()
    return [dict(r) for r in rows]
