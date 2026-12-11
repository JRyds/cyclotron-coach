"""Labels, feel and the athlete's input on an activity (v1 activity_log.py).

RPE and feel come from the FIT file when the Edge recorded them (session workout_rpe / 10 and workout_feel); a
typed value never overwrites what the Edge recorded (D2 section 4).
"""

from cyclotron.platform import api as platform

TAG_GROUPS = [
    (
        "Training",
        [
            ("easy", "Easy", "Recovery spin, Z1"),
            ("endurance", "Endurance", "Steady aerobic riding, Z2"),
            ("tempo", "Tempo", "Z3 efforts with rests"),
            ("sweet_spot", "Sweet spot", "Just below FTP, 88-94%"),
            ("threshold", "Threshold", "At FTP, 95-105%, or over-unders"),
            ("vo2max", "VO2 max", "Z5, 106-120%, with rests"),
            ("anaerobic", "Anaerobic", "Z6+, over 120%, short and hard"),
        ],
    ),
    (
        "Tests",
        [
            ("test_5min", "5-minute test", "Hardest 5 min you can hold"),
            ("test_20min", "20-minute test", "Hard, steady 20 min; sets FTP"),
        ],
    ),
    (
        "Rides and events",
        [
            ("group", "Group", "Unstructured, mixed efforts"),
            ("gran_fondo", "Gran fondo", "Mass-start sportive"),
            ("brevet", "Brevet", "Randonnée, 200 km or more"),
            ("commute", "Commute", "Riding to get somewhere, incl. city bike"),
        ],
    ),
]
TAGS = [key for _, tags in TAG_GROUPS for key, _, _ in tags]
TAG_NAMES = {key: name for _, tags in TAG_GROUPS for key, name, _ in tags}
TAG_LINES = {key: line for _, tags in TAG_GROUPS for key, _, line in tags}
FEEL_CHOICES = [(0, "Very weak"), (25, "Weak"), (50, "Normal"), (75, "Strong"), (100, "Very strong")]


def feel_name(value) -> str | None:
    """The feel word for a 0-100 feel value (the Edge's scale), nearest step as v1 activity_format.feel."""
    if value is None:
        return None
    return min(FEEL_CHOICES, key=lambda choice: abs(choice[0] - value))[1]


CHECK_ANSWERS = ("off_day", "keep")  # the third answer, change the label, is the input form


def get(athlete_id: int, activity_id: int) -> dict:
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT i.label, i.notes, i.rpe, i.rpe_source, i.feel, i.feel_source, i.off_day, i.updated_utc, "
            "k.label AS kept_label FROM activities_items a LEFT JOIN activities_input i ON i.activity_id = a.id "
            "LEFT JOIN activities_keep_label k ON k.activity_id = a.id WHERE a.id = ? AND a.athlete_id = ?",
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
    """The input form: label, notes, typed RPE and feel, off day. Typed RPE or feel never replace the device's."""
    allowed = {"label", "notes", "rpe", "feel", "off_day"}
    if set(fields) - allowed:
        raise ValueError(f"Unknown fields {sorted(set(fields) - allowed)}")
    if fields.get("label") not in (None, *TAGS):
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
                conn.execute(f"UPDATE activities_input SET {key} = ? WHERE activity_id = ?",
                             (int(value) if key == "off_day" else value, activity_id))  # fmt: skip
        conn.execute("UPDATE activities_input SET updated_utc = ? WHERE activity_id = ?",
                     (platform.utc_now(), activity_id))  # fmt: skip


def answer_check(athlete_id: int, activity_id: int, answer: str) -> bool:
    """Answer a failed tag check: mark an off day, or keep the label (for that label only). False when there's
    no label to answer on or the answer is unknown (v1)."""
    if answer not in CHECK_ANSWERS:
        return False
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT label FROM activities_input WHERE activity_id = ? AND athlete_id = ? AND label IS NOT NULL",
            (activity_id, athlete_id),
        ).fetchone()
        if row is None:
            return False
        if answer == "off_day":
            conn.execute("UPDATE activities_input SET off_day = 1, updated_utc = ? WHERE activity_id = ?",
                         (platform.utc_now(), activity_id))  # fmt: skip
        else:
            conn.execute(
                "INSERT INTO activities_keep_label (activity_id, athlete_id, label) VALUES (?, ?, ?) "
                "ON CONFLICT (activity_id) DO UPDATE SET label = excluded.label",
                (activity_id, athlete_id, row["label"]),
            )
    return True
