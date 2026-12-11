"""What the athlete set out to do, feel and the athlete's input on an activity (v1 activity_log.py, changed
by JP on 11 Dec: intent instead of v1's training labels, no off day).

RPE and feel come from the FIT file when the Edge recorded them (session workout_rpe / 10 and workout_feel); a
typed value never overwrites what the Edge recorded (D2 section 4).
"""

from cyclotron.platform import api as platform

# "What did you set out to do?" (JP 11 Dec): the athlete's intent, the one thing the ride data can't show. What the
# ride turned out to be is worked out from the data (analysis.kind); the trends never read this answer.
INTENTS = [
    ("unstructured", "Unstructured", "No set plan: you rode how you felt"),
    ("easy", "Easy", "Recovery or a light spin"),
    ("steady", "Steady", "Long, even, aerobic riding"),
    ("hard", "Hard", "Efforts or intervals"),
]
# Test is the fifth choice; it opens the tests D2 section 10 offers. The coach is told, and the data profile counts
# the test's efforts as real; offering its result as a new FTP or CP card is 2.1's suggestions module.
TESTS = [
    ("test_20min", "20-minute test", "One 20-minute steady all-out effort"),
    ("test_5min", "5-minute test", "One solid 5-minute effort, on another day from the 20-minute one"),
    ("test_8min", "8-minute test", "Two 8-minute all-out efforts, 10 minutes easy between"),
    ("test_ramp", "Ramp test", "Steps rising each minute until you can't go on"),
    ("test_cp", "Critical power test", "3, 7 and 12 minutes all-out, 30 minutes easy between"),
    ("test_progression", "Progression test", "5-10 minutes just under target, then hold 100% as long as possible"),
]
LABELS = [key for key, _, _ in INTENTS + TESTS]
LABEL_NAMES = {key: name for key, name, _ in INTENTS + TESTS}
LABEL_LINES = {key: line for key, _, line in INTENTS + TESTS}
FEEL_CHOICES = [(0, "Very weak"), (25, "Weak"), (50, "Normal"), (75, "Strong"), (100, "Very strong")]


def feel_name(value) -> str | None:
    """The feel word for a 0-100 feel value (the Edge's scale), nearest step as v1 activity_format.feel."""
    if value is None:
        return None
    return min(FEEL_CHOICES, key=lambda choice: abs(choice[0] - value))[1]


CHECK_NOTE_MAX = 500


def get(athlete_id: int, activity_id: int) -> dict:
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT i.label, i.notes, i.rpe, i.rpe_source, i.feel, i.feel_source, i.check_answered, i.check_note, "
            "i.updated_utc FROM activities_items a LEFT JOIN activities_input i ON i.activity_id = a.id "
            "WHERE a.id = ? AND a.athlete_id = ?",
            (activity_id, athlete_id),
        ).fetchone()
    return {k: row[k] for k in row.keys()} if row else {}


def _ensure(conn, athlete_id: int, activity_id: int) -> None:
    owner = conn.execute("SELECT athlete_id FROM activities_items WHERE id = ?", (activity_id,)).fetchone()
    if owner is None or owner[0] != athlete_id:
        raise LookupError("No such activity for this athlete")
    conn.execute(
        "INSERT INTO activities_input (activity_id, athlete_id, updated_utc) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
        (activity_id, athlete_id, platform.utc_now()),
    )


def set_device_effort(athlete_id: int, activity_id: int, rpe: int | None, feel: int | None) -> None:
    """What the Edge recorded, kept as the device's."""
    with platform.connect() as conn:
        _ensure(conn, athlete_id, activity_id)
        if rpe is not None:
            conn.execute("UPDATE activities_input SET rpe = ?, rpe_source = 'device' WHERE activity_id = ?",
                         (rpe, activity_id))  # fmt: skip
        if feel is not None:
            conn.execute("UPDATE activities_input SET feel = ?, feel_source = 'device' WHERE activity_id = ?",
                         (feel, activity_id))  # fmt: skip


def set_input(athlete_id: int, activity_id: int, **fields) -> None:
    """The input form: what the athlete set out to do (label), notes, typed RPE and feel. Typed RPE or feel never
    replace the device's."""
    allowed = {"label", "notes", "rpe", "feel"}
    if set(fields) - allowed:
        raise ValueError(f"Unknown fields {sorted(set(fields) - allowed)}")
    if fields.get("label") not in (None, *LABELS):
        raise ValueError(f"Unknown label {fields['label']!r}")
    if fields.get("feel") not in (None, *(v for v, _ in FEEL_CHOICES)):
        raise ValueError("Feel must be one of the five steps")
    with platform.connect() as conn:
        _ensure(conn, athlete_id, activity_id)
        current = conn.execute("SELECT * FROM activities_input WHERE activity_id = ?", (activity_id,)).fetchone()
        for key, value in fields.items():
            if key in ("rpe", "feel"):
                if current[f"{key}_source"] == "device":
                    continue
                conn.execute(f"UPDATE activities_input SET {key} = ?, {key}_source = ? WHERE activity_id = ?",
                             (value, "typed" if value is not None else None, activity_id))  # fmt: skip
            else:
                value = (value.strip() or None) if key == "notes" and isinstance(value, str) else value
                conn.execute(f"UPDATE activities_input SET {key} = ? WHERE activity_id = ?", (value, activity_id))
        conn.execute("UPDATE activities_input SET updated_utc = ? WHERE activity_id = ?",
                     (platform.utc_now(), activity_id))  # fmt: skip


def answer_check(athlete_id: int, activity_id: int, note: str) -> None:
    """Answer the heart-rate check ("anything going on?"). The note may be empty; it goes to the coach as is."""
    note = (note or "").strip()[:CHECK_NOTE_MAX] or None
    with platform.connect() as conn:
        _ensure(conn, athlete_id, activity_id)
        conn.execute("UPDATE activities_input SET check_answered = 1, check_note = ?, updated_utc = ? "
                     "WHERE activity_id = ?", (note, platform.utc_now(), activity_id))  # fmt: skip
