"""Automatic and manual ride matching, unmatching, and intent copying (annex C.5.10 & E.25, decisions 2 & 3)."""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.platform import api as platform


def _copy_intent(athlete_id: int, activity_id: int, intent: str | None, noted: frozenset[int]) -> None:
    """Copy a planned workout's intent onto a matched ride only when it has no intent and no coach note (decision 2)."""
    if not intent or activity_id in noted:
        return
    current = activities.get_input(athlete_id, activity_id)
    if current.get("label") is None:
        activities.set_input(athlete_id, activity_id, label=intent)


def match(
    athlete_id: int,
    noted: frozenset[int] = frozenset(),
    only: frozenset[int] | None = None,
) -> int:
    """Automatically match cycling rides to current unmatched sessions on the same day with the exact workout name.
    When `only` is given, only those activity ids are considered. Oldest ride first, strictly 1-to-1, earliest
    planned session wins a tie. Returns how many were matched."""
    if only is not None and not only:
        return 0
    with platform.connect() as conn:
        matched_activities = {
            r[0] for r in conn.execute("SELECT activity_id FROM calendar_matches WHERE athlete_id = ?", (athlete_id,))
        }
        unmatched_activities = {
            r[0] for r in conn.execute("SELECT activity_id FROM calendar_unmatched WHERE athlete_id = ?", (athlete_id,))
        }
        session_dates = {
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT local_date FROM calendar_sessions WHERE athlete_id = ? AND replaced_utc IS NULL",
                (athlete_id,),
            )
        }
    if not session_dates:
        return 0
    skip_activities = matched_activities | unmatched_activities
    rides = [
        a
        for a in activities.list(athlete_id)
        if a["sport"] == "cycling"
        and a.get("workout_name")
        and a["local_date"] in session_dates
        and a["id"] not in skip_activities
        and (only is None or a["id"] in only)
    ]
    rides.sort(key=lambda a: (a["start_utc"], a["id"]))
    matched: list[tuple[int, str | None]] = []
    with platform.connect() as conn:
        for ride in rides:
            row = conn.execute(
                """SELECT p.id, v.intent FROM calendar_sessions p
                   JOIN calendar_workout_versions v ON v.id = p.workout_version_id
                   WHERE p.athlete_id = ? AND p.local_date = ? AND p.replaced_utc IS NULL AND v.name = ?
                     AND NOT EXISTS (SELECT 1 FROM calendar_matches m WHERE m.session_id = p.id)
                   ORDER BY p.id LIMIT 1""",
                (athlete_id, ride["local_date"], ride["workout_name"]),
            ).fetchone()
            if row is None:
                continue
            conn.execute(
                "INSERT INTO calendar_matches (session_id, athlete_id, activity_id, matched_by, matched_utc) "
                "VALUES (?, ?, ?, 'name', ?)",
                (row["id"], athlete_id, ride["id"], platform.utc_now()),
            )
            matched.append((ride["id"], row["intent"]))
    for activity_id, intent in matched:
        _copy_intent(athlete_id, activity_id, intent, noted)
    return len(matched)


def match_by_hand(
    athlete_id: int,
    session_id: int,
    activity_id: int,
    noted: frozenset[int] = frozenset(),
) -> None:
    """Match an unmatched cycling ride on the same day to a current unmatched session."""
    ride = activities.get(athlete_id, activity_id)
    with platform.connect() as conn:
        row = conn.execute(
            """SELECT p.id, p.local_date, v.intent FROM calendar_sessions p
               JOIN calendar_workout_versions v ON v.id = p.workout_version_id
               WHERE p.id = ? AND p.athlete_id = ? AND p.replaced_utc IS NULL""",
            (session_id, athlete_id),
        ).fetchone()
        if row is None:
            raise LookupError(f"No current session {session_id} for athlete {athlete_id}.")
        if ride is None or ride.get("hidden") or ride["local_date"] != row["local_date"] or ride["sport"] != "cycling":
            raise ValueError("Choose a cycling ride on the session's day.")
        if conn.execute("SELECT 1 FROM calendar_matches WHERE session_id = ?", (session_id,)).fetchone():
            raise ValueError("That session is already matched to a ride.")
        if conn.execute("SELECT 1 FROM calendar_matches WHERE activity_id = ?", (activity_id,)).fetchone():
            raise ValueError("That ride is already matched to a session.")
        conn.execute(
            "INSERT INTO calendar_matches (session_id, athlete_id, activity_id, matched_by, matched_utc) "
            "VALUES (?, ?, ?, 'hand', ?)",
            (session_id, athlete_id, activity_id, platform.utc_now()),
        )
        conn.execute(
            "DELETE FROM calendar_unmatched WHERE athlete_id = ? AND activity_id = ?",
            (athlete_id, activity_id),
        )
        intent = row["intent"]
    _copy_intent(athlete_id, activity_id, intent, noted)


def unmatch(athlete_id: int, session_id: int) -> bool:
    """Remove a session's ride match, remember the ride as unmatched by hand, and leave intent untouched (decision 3)."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT activity_id FROM calendar_matches WHERE session_id = ? AND athlete_id = ?",
            (session_id, athlete_id),
        ).fetchone()
        if row is None:
            return False
        conn.execute(
            "DELETE FROM calendar_matches WHERE session_id = ? AND athlete_id = ?",
            (session_id, athlete_id),
        )
        conn.execute(
            "INSERT OR REPLACE INTO calendar_unmatched (athlete_id, activity_id, unmatched_utc) VALUES (?, ?, ?)",
            (athlete_id, row["activity_id"], platform.utc_now()),
        )
        return True


def rides_to_match(athlete_id: int, day: date | str) -> list[dict]:
    """Unmatched cycling rides on a day, oldest first, for matching by hand."""
    day_str = day.isoformat() if isinstance(day, date) else day
    with platform.connect() as conn:
        matched = {
            r[0] for r in conn.execute("SELECT activity_id FROM calendar_matches WHERE athlete_id = ?", (athlete_id,))
        }
    rides = [
        a
        for a in activities.list(athlete_id, start=day_str, end=day_str)
        if a["sport"] == "cycling" and a["id"] not in matched
    ]
    rides.sort(key=lambda a: (a["start_utc"], a["id"]))
    return rides
