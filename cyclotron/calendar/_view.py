"""Reading planned sessions with their workout details, Missed state, planned seconds, and matched ride."""

import sqlite3
from dataclasses import dataclass
from datetime import date

from cyclotron.calendar import _figures, _workout_store
from cyclotron.calendar._check_steps import Workout
from cyclotron.platform import api as platform

SESSION_SELECT = """SELECT p.id, p.local_date, p.workout_version_id, p.source, v.workout_id, v.name, v.notes, v.intent,
                  m.activity_id, m.matched_by
           FROM calendar_sessions p JOIN calendar_workout_versions v ON v.id = p.workout_version_id
           LEFT JOIN calendar_matches m ON m.session_id = p.id
           WHERE p.athlete_id = ? AND p.replaced_utc IS NULL"""


@dataclass
class Session:
    """A current planned session as the calendar shows it."""

    id: int
    local_date: str
    workout_id: int
    version_id: int
    source: str
    name: str
    notes: str
    intent: str | None
    duration: str
    planned_s: int
    open_steps: int
    workout: Workout
    activity_id: int | None
    matched_by: str | None
    missed: bool


def _build(conn: sqlite3.Connection, r: sqlite3.Row, today: date) -> Session:
    workout = _workout_store.load_version(conn, r["workout_version_id"])
    planned_s, open_steps = _figures.total_time(workout)
    return Session(
        id=r["id"],
        local_date=r["local_date"],
        workout_id=r["workout_id"],
        version_id=r["workout_version_id"],
        source=r["source"],
        name=r["name"],
        notes=r["notes"],
        intent=r["intent"],
        duration=_figures.duration_text(workout),
        planned_s=planned_s,
        open_steps=open_steps,
        workout=workout,
        activity_id=r["activity_id"],
        matched_by=r["matched_by"],
        missed=r["activity_id"] is None and date.fromisoformat(r["local_date"]) < today,
    )


def sessions(athlete_id: int, start: date, end: date, today: date) -> list[Session]:
    """Current sessions from start to end (inclusive), by date then when planned."""
    with platform.connect() as conn:
        rows = conn.execute(
            f"{SESSION_SELECT} AND p.local_date BETWEEN ? AND ? ORDER BY p.local_date, p.id",
            (athlete_id, start.isoformat(), end.isoformat()),
        ).fetchall()
        return [_build(conn, r, today) for r in rows]


def session(athlete_id: int, session_id: int, today: date) -> Session | None:
    """One current session of the athlete's, or None."""
    with platform.connect() as conn:
        row = conn.execute(f"{SESSION_SELECT} AND p.id = ?", (athlete_id, session_id)).fetchone()
        return None if row is None else _build(conn, row, today)


def earliest_date(athlete_id: int) -> date | None:
    """Earliest current planned session or note date for Prev-button bounds, or None."""
    with platform.connect() as conn:
        s = conn.execute(
            "SELECT MIN(local_date) FROM calendar_sessions WHERE athlete_id = ? AND replaced_utc IS NULL",
            (athlete_id,),
        ).fetchone()[0]
        n = conn.execute(
            "SELECT MIN(local_date) FROM calendar_notes WHERE athlete_id = ? AND replaced_utc IS NULL",
            (athlete_id,),
        ).fetchone()[0]
    dates = [date.fromisoformat(d) for d in (s, n) if d]
    return min(dates) if dates else None
