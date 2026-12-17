"""Planned sessions CRUD, version adoption, and workout save/delete (v1 plan.py, annex E.25)."""

import sqlite3
from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar import _changes, _workout_store
from cyclotron.calendar._check_steps import Problem, Workout, check_workout
from cyclotron.platform import api as platform


def _current(conn: sqlite3.Connection, athlete_id: int, session_id: int) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM calendar_sessions WHERE id = ? AND athlete_id = ? AND replaced_utc IS NULL",
        (session_id, athlete_id),
    ).fetchone()
    if row is None:
        raise LookupError(f"No current session {session_id} for athlete {athlete_id}.")
    return row


def _is_matched(conn: sqlite3.Connection, session_id: int) -> bool:
    return conn.execute("SELECT 1 FROM calendar_matches WHERE session_id = ?", (session_id,)).fetchone() is not None


def _replace(conn: sqlite3.Connection, old: sqlite3.Row, local_date: str, version_id: int, source: str) -> int:
    now = platform.utc_now()
    conn.execute("UPDATE calendar_sessions SET replaced_utc = ? WHERE id = ?", (now, old["id"]))
    return conn.execute(
        "INSERT INTO calendar_sessions (athlete_id, local_date, workout_version_id, source, replaces_id, created_utc) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (old["athlete_id"], local_date, version_id, source, old["id"], now),
    ).lastrowid


def _schedule_conn(
    conn: sqlite3.Connection,
    athlete_id: int,
    workout_id: int,
    day: date,
    source: str = "athlete",
    via: str = "calendar",
    coach_action_id: int | None = None,
) -> int:
    stored = _workout_store.get(conn, athlete_id, workout_id)
    if stored is None:
        raise LookupError(f"No workout {workout_id} for athlete {athlete_id}.")
    now = platform.utc_now()
    session_id = conn.execute(
        "INSERT INTO calendar_sessions (athlete_id, local_date, workout_version_id, source, created_utc) "
        "VALUES (?, ?, ?, ?, ?)",
        (athlete_id, day.isoformat(), stored.version_id, source, now),
    ).lastrowid
    _changes.record(
        conn,
        athlete_id,
        session_id,
        "added",
        source,
        via,
        to_date=day.isoformat(),
        to_version_id=stored.version_id,
        coach_action_id=coach_action_id,
        created_utc=now,
    )
    return session_id


def schedule(
    athlete_id: int,
    workout_id: int,
    day: date,
    today: date,
    source: str = "athlete",
    via: str = "calendar",
) -> int:
    """Put a workout's newest version on a day and log the change. Returns the session id."""
    with platform.connect() as conn:
        return _schedule_conn(conn, athlete_id, workout_id, day, source, via)


def _move_conn(
    conn: sqlite3.Connection,
    athlete_id: int,
    session_id: int,
    day: date,
    session_source: str,
    log_source: str,
    via: str = "calendar",
    coach_action_id: int | None = None,
) -> int:
    old = _current(conn, athlete_id, session_id)
    if _is_matched(conn, session_id):
        raise ValueError("A session matched to a ride stays on the ride's day.")
    if old["local_date"] == day.isoformat():
        return session_id
    new_id = _replace(conn, old, day.isoformat(), old["workout_version_id"], session_source)
    _changes.record(
        conn,
        athlete_id,
        new_id,
        "moved",
        log_source,
        via,
        from_date=old["local_date"],
        to_date=day.isoformat(),
        from_version_id=old["workout_version_id"],
        to_version_id=old["workout_version_id"],
        coach_action_id=coach_action_id,
    )
    return new_id


def move(
    athlete_id: int,
    session_id: int,
    day: date,
    today: date,
    source: str = "athlete",
    via: str = "calendar",
) -> int:
    """Move a current unmatched session to another day. A matched session stays where its ride is."""
    with platform.connect() as conn:
        return _move_conn(conn, athlete_id, session_id, day, source, source, via)


def _remove_conn(
    conn: sqlite3.Connection,
    athlete_id: int,
    session_id: int,
    source: str = "athlete",
    via: str = "calendar",
    coach_action_id: int | None = None,
) -> None:
    old = _current(conn, athlete_id, session_id)
    now = platform.utc_now()
    conn.execute("UPDATE calendar_sessions SET replaced_utc = ? WHERE id = ?", (now, session_id))
    _changes.record(
        conn,
        athlete_id,
        session_id,
        "removed",
        source,
        via,
        from_date=old["local_date"],
        from_version_id=old["workout_version_id"],
        coach_action_id=coach_action_id,
        created_utc=now,
    )


def remove(athlete_id: int, session_id: int, today: date, source: str = "athlete", via: str = "calendar") -> None:
    """Remove a current session from the calendar (marks replaced_utc, keeps history)."""
    with platform.connect() as conn:
        _remove_conn(conn, athlete_id, session_id, source, via)


def _adopt_version(
    conn: sqlite3.Connection,
    athlete_id: int,
    workout_id: int,
    version_id: int,
    today: date,
    source: str = "athlete",
) -> int:
    """Move today-and-later unmatched sessions of a workout onto its new version."""
    rows = conn.execute(
        """SELECT p.* FROM calendar_sessions p JOIN calendar_workout_versions v ON v.id = p.workout_version_id
           WHERE p.athlete_id = ? AND v.workout_id = ? AND p.replaced_utc IS NULL AND p.local_date >= ?
             AND p.workout_version_id <> ?
             AND NOT EXISTS (SELECT 1 FROM calendar_matches m WHERE m.session_id = p.id)""",
        (athlete_id, workout_id, today.isoformat(), version_id),
    ).fetchall()
    for row in rows:
        new_id = _replace(conn, row, row["local_date"], version_id, row["source"])
        _changes.record(
            conn,
            athlete_id,
            new_id,
            "changed",
            source,
            "workout",
            from_date=row["local_date"],
            to_date=row["local_date"],
            from_version_id=row["workout_version_id"],
            to_version_id=version_id,
        )
    return len(rows)


def save_workout(
    athlete_id: int,
    workout_id: int | None,
    draft: dict | Workout,
    today: date,
    source: str = "athlete",
) -> int | list[Problem]:
    """Validate, write a new workout version, move today-and-later unmatched sessions to it, and record changes.
    Returns the workout id, or a list of Problems if invalid."""
    erg_on = bool(athletes.settings_on(athlete_id, today).get("erg"))
    problems = check_workout(draft, erg_on)
    if problems:
        return problems
    workout = draft if isinstance(draft, Workout) else Workout.model_validate(draft)
    with platform.connect() as conn:
        saved = _workout_store.save(conn, athlete_id, workout, workout_id, source)
        if workout_id is not None:
            _adopt_version(conn, athlete_id, saved.workout_id, saved.version_id, today, source)
        return saved.workout_id


def future_sessions(athlete_id: int, workout_id: int, today: date) -> list[str]:
    """Dates of a workout's current unmatched sessions from today onward (what deleting it removes)."""
    with platform.connect() as conn:
        rows = conn.execute(
            """SELECT p.local_date FROM calendar_sessions p JOIN calendar_workout_versions v ON v.id = p.workout_version_id
               WHERE p.athlete_id = ? AND v.workout_id = ? AND p.replaced_utc IS NULL AND p.local_date >= ?
                 AND NOT EXISTS (SELECT 1 FROM calendar_matches m WHERE m.session_id = p.id)
               ORDER BY p.local_date""",
            (athlete_id, workout_id, today.isoformat()),
        ).fetchall()
    return [r["local_date"] for r in rows]


def delete_workout(athlete_id: int, workout_id: int, today: date, source: str = "athlete") -> bool:
    """Soft-delete a workout and remove its unmatched sessions from today onward; past and matched stay intact."""
    with platform.connect() as conn:
        rows = conn.execute(
            """SELECT p.id FROM calendar_sessions p JOIN calendar_workout_versions v ON v.id = p.workout_version_id
               WHERE p.athlete_id = ? AND v.workout_id = ? AND p.replaced_utc IS NULL AND p.local_date >= ?
                 AND NOT EXISTS (SELECT 1 FROM calendar_matches m WHERE m.session_id = p.id)""",
            (athlete_id, workout_id, today.isoformat()),
        ).fetchall()
        if not _workout_store.delete(conn, athlete_id, workout_id):
            return False
        for row in rows:
            _remove_conn(conn, athlete_id, row["id"], source=source, via="delete")
        return True


def clear_future_coach_sessions(athlete_id: int, from_date: date) -> int:
    """Remove unmatched coach-planned sessions from from_date onward (Start again, onboarding.md §4)."""
    with platform.connect() as conn:
        rows = conn.execute(
            """SELECT p.id FROM calendar_sessions p
               WHERE p.athlete_id = ? AND p.source = 'coach' AND p.replaced_utc IS NULL AND p.local_date >= ?
                 AND NOT EXISTS (SELECT 1 FROM calendar_matches m WHERE m.session_id = p.id)""",
            (athlete_id, from_date.isoformat()),
        ).fetchall()
        for row in rows:
            _remove_conn(conn, athlete_id, row["id"], source="athlete", via="delete")
    return len(rows)
