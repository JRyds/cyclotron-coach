"""Calendar notes: dated local reminders, versioned via replacement rows (v1 0022_calendar_notes.sql)."""

from datetime import date

from cyclotron.platform import api as platform


def _clean(title: str, note: str) -> tuple[str, str]:
    title = (title or "").strip()
    if not title:
        raise ValueError("Give the note a title.")
    return title, (note or "").strip()


def add_note(athlete_id: int, day: date, title: str, note: str = "") -> int:
    """Add a local calendar note on a day. Returns its id."""
    title, note = _clean(title, note)
    with platform.connect() as conn:
        return conn.execute(
            "INSERT INTO calendar_notes (athlete_id, local_date, title, note, created_utc) VALUES (?, ?, ?, ?, ?)",
            (athlete_id, day.isoformat(), title, note, platform.utc_now()),
        ).lastrowid


def edit_note(athlete_id: int, note_id: int, day: date, title: str, note: str = "") -> int:
    """Edit a current calendar note by writing a replacement row. Returns the new row's id."""
    title, note = _clean(title, note)
    now = platform.utc_now()
    with platform.connect() as conn:
        old = conn.execute(
            "SELECT id FROM calendar_notes WHERE id = ? AND athlete_id = ? AND replaced_utc IS NULL",
            (note_id, athlete_id),
        ).fetchone()
        if old is None:
            raise LookupError(f"No current note {note_id} for athlete {athlete_id}.")
        conn.execute("UPDATE calendar_notes SET replaced_utc = ? WHERE id = ?", (now, note_id))
        return conn.execute(
            "INSERT INTO calendar_notes (athlete_id, local_date, title, note, replaces_id, created_utc) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (athlete_id, day.isoformat(), title, note, note_id, now),
        ).lastrowid


def delete_note(athlete_id: int, note_id: int) -> bool:
    """Mark a current calendar note replaced (deleted). Returns True if it existed."""
    with platform.connect() as conn:
        return bool(
            conn.execute(
                "UPDATE calendar_notes SET replaced_utc = ? WHERE id = ? AND athlete_id = ? AND replaced_utc IS NULL",
                (platform.utc_now(), note_id, athlete_id),
            ).rowcount
        )


def notes(athlete_id: int, start: date, end: date) -> list[dict]:
    """Current calendar notes from start to end (inclusive), by date then id."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT id, local_date, title, note, created_utc FROM calendar_notes "
            "WHERE athlete_id = ? AND replaced_utc IS NULL AND local_date BETWEEN ? AND ? "
            "ORDER BY local_date, id",
            (athlete_id, start.isoformat(), end.isoformat()),
        ).fetchall()
    return [dict(r) for r in rows]


def note(athlete_id: int, note_id: int) -> dict | None:
    """One current calendar note of the athlete's, or None."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT id, local_date, title, note, created_utc FROM calendar_notes "
            "WHERE id = ? AND athlete_id = ? AND replaced_utc IS NULL",
            (note_id, athlete_id),
        ).fetchone()
    return dict(row) if row else None
