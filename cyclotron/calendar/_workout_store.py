"""Workout storage and versioning: save, load_version, library, get, duplicate, delete (v1 workouts.py)."""

import sqlite3
from dataclasses import dataclass

from cyclotron.calendar._check_steps import Repeat, Step, Workout
from cyclotron.calendar._check_targets import Target
from cyclotron.calendar._limits import NAME_MAX, STEP_COLUMNS, TARGET_COLUMNS
from cyclotron.platform import api as platform

NEWEST = (
    "SELECT w.id, w.created_utc, v.id AS version_id, v.version_no, v.created_utc AS updated_utc "
    "FROM calendar_workouts w JOIN calendar_workout_versions v ON v.workout_id = w.id "
    "AND v.version_no = (SELECT MAX(version_no) FROM calendar_workout_versions WHERE workout_id = w.id) "
    "WHERE w.athlete_id = ? AND w.deleted_utc IS NULL"
)


def _step_row(step: Step) -> dict:
    return {
        "step_type": step.type,
        "duration_kind": step.duration_kind,
        "duration_s": step.duration_s,
        "duration_m": step.duration_m,
        "duration_kcal": step.duration_kcal,
        "duration_pct": step.duration_pct,
        "repeat_from_step": None,
        "repeat_count": None,
        "skip_last_recover": None,
        "note": step.note,
    }


def to_rows(workout: Workout) -> tuple[list[dict], list[dict]]:
    """Garmin's order: a repeat's steps, then the repeat row pointing back at the first of them."""
    rows: list[dict] = []
    targets: list[dict] = []

    def add(step: Step) -> None:
        no = len(rows)
        rows.append({**_step_row(step), "step_no": no})
        for slot, t in (("primary", step.target), ("secondary", step.secondary)):
            if t.is_range:
                targets.append({**t.model_dump(exclude={"kind"}), "kind": t.kind, "step_no": no, "slot": slot})

    for item in workout.items:
        if isinstance(item, Step):
            add(item)
            continue
        first = len(rows)
        for s in item.steps:
            add(s)
        rows.append(
            {
                **dict.fromkeys(STEP_COLUMNS),
                "step_no": len(rows),
                "step_type": "repeat",
                "repeat_from_step": first,
                "repeat_count": item.count,
                "skip_last_recover": int(item.skip_last_recover),
                "note": "",
            }
        )
    return rows, targets


def _target(row) -> Target:
    return Target(**{k: row[k] for k in TARGET_COLUMNS if k not in ("step_no", "slot")})


def from_rows(rows: list, target_rows: list = ()) -> list:
    """Stored rows back into Step and Repeat items."""
    by_step: dict[tuple[int, str], Target] = {(r["step_no"], r["slot"]): _target(r) for r in target_rows}
    items: list = []
    pending: list[tuple[int, Step]] = []
    for row in rows:
        no = row["step_no"]
        if row["step_type"] != "repeat":
            pending.append(
                (
                    no,
                    Step(
                        type=row["step_type"],
                        duration_kind=row["duration_kind"],
                        duration_s=row["duration_s"],
                        duration_m=row["duration_m"],
                        duration_kcal=row["duration_kcal"],
                        duration_pct=row["duration_pct"],
                        target=by_step.get((no, "primary"), Target()),
                        secondary=by_step.get((no, "secondary"), Target()),
                        note=row["note"],
                    ),
                )
            )
            continue
        start = row["repeat_from_step"]
        if not pending or start < pending[0][0]:
            raise ValueError(f"Repeat at step {no} points at steps already used.")
        inside = [s for n, s in pending if n >= start]
        items.extend(s for n, s in pending if n < start)
        items.append(Repeat(count=row["repeat_count"], skip_last_recover=bool(row["skip_last_recover"]), steps=inside))
        pending = []
    items.extend(s for _, s in pending)
    return items


@dataclass
class Saved:
    """What a save wrote: the workout and its new version."""

    workout_id: int
    version_id: int
    version_no: int


@dataclass
class Stored:
    """A workout in the library at its newest version, with its dates."""

    id: int
    version_id: int
    version_no: int
    workout: Workout
    created_utc: str
    updated_utc: str


def save(
    conn: sqlite3.Connection,
    athlete_id: int,
    workout: Workout,
    workout_id: int | None = None,
    source: str = "athlete",
) -> Saved:
    """Create a workout, or write a new immutable version of an existing one."""
    now = platform.utc_now()
    if workout_id is None:
        workout_id = conn.execute(
            "INSERT INTO calendar_workouts (athlete_id, created_utc) VALUES (?, ?)", (athlete_id, now)
        ).lastrowid
        version_no = 1
    else:
        found = conn.execute(
            "SELECT 1 FROM calendar_workouts WHERE id = ? AND athlete_id = ? AND deleted_utc IS NULL",
            (workout_id, athlete_id),
        ).fetchone()
        if found is None:
            raise LookupError(f"No workout {workout_id} for athlete {athlete_id}.")
        version_no = conn.execute(
            "SELECT MAX(version_no) + 1 FROM calendar_workout_versions WHERE workout_id = ?", (workout_id,)
        ).fetchone()[0]
    version_id = conn.execute(
        "INSERT INTO calendar_workout_versions (athlete_id, workout_id, version_no, name, notes, intent, source, created_utc) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (athlete_id, workout_id, version_no, workout.name, workout.notes, workout.intent, source, now),
    ).lastrowid
    rows, targets = to_rows(workout)
    conn.executemany(
        f"INSERT INTO calendar_workout_steps (athlete_id, workout_version_id, {', '.join(STEP_COLUMNS)}) "
        f"VALUES (:athlete_id, :version, {', '.join(':' + c for c in STEP_COLUMNS)})",
        [{**r, "athlete_id": athlete_id, "version": version_id} for r in rows],
    )
    conn.executemany(
        f"INSERT INTO calendar_workout_targets (athlete_id, workout_version_id, {', '.join(TARGET_COLUMNS)}) "
        f"VALUES (:athlete_id, :version, {', '.join(':' + c for c in TARGET_COLUMNS)})",
        [{**t, "athlete_id": athlete_id, "version": version_id} for t in targets],
    )
    return Saved(workout_id, version_id, version_no)


def load_version(conn: sqlite3.Connection, version_id: int) -> Workout:
    """A stored version as a Workout."""
    head = conn.execute(
        "SELECT name, notes, intent FROM calendar_workout_versions WHERE id = ?", (version_id,)
    ).fetchone()
    if head is None:
        raise LookupError(f"No workout version {version_id}.")
    rows = conn.execute(
        "SELECT * FROM calendar_workout_steps WHERE workout_version_id = ? ORDER BY step_no", (version_id,)
    ).fetchall()
    targets = conn.execute(
        "SELECT * FROM calendar_workout_targets WHERE workout_version_id = ?", (version_id,)
    ).fetchall()
    return Workout(name=head["name"], notes=head["notes"], intent=head["intent"], items=from_rows(rows, targets))


def _stored(conn: sqlite3.Connection, head) -> Stored:
    return Stored(
        head["id"],
        head["version_id"],
        head["version_no"],
        load_version(conn, head["version_id"]),
        head["created_utc"],
        head["updated_utc"],
    )


def get(conn: sqlite3.Connection, athlete_id: int, workout_id: int) -> Stored | None:
    """A workout in the athlete's library (not deleted) at its newest version, or None."""
    head = conn.execute(f"{NEWEST} AND w.id = ?", (athlete_id, workout_id)).fetchone()
    return None if head is None else _stored(conn, head)


def library(conn: sqlite3.Connection, athlete_id: int) -> list[Stored]:
    """The athlete's workouts at their newest versions, most recently edited first."""
    heads = conn.execute(f"{NEWEST} ORDER BY v.created_utc DESC, w.id DESC", (athlete_id,)).fetchall()
    return [_stored(conn, h) for h in heads]


def duplicate(conn: sqlite3.Connection, athlete_id: int, workout_id: int) -> int | None:
    """Copy a workout's newest version as a new workout; returns the copy's id, or None when not found."""
    stored = get(conn, athlete_id, workout_id)
    if stored is None:
        return None
    name = f"{stored.workout.name} (copy)"
    if len(name) > NAME_MAX:
        name = f"{stored.workout.name[: NAME_MAX - 7].rstrip()} (copy)"
    return save(conn, athlete_id, stored.workout.model_copy(update={"name": name})).workout_id


def delete(conn: sqlite3.Connection, athlete_id: int, workout_id: int) -> bool:
    """Soft-delete a workout from the library; its versions stay so past sessions keep their name."""
    return bool(
        conn.execute(
            "UPDATE calendar_workouts SET deleted_utc = ? WHERE id = ? AND athlete_id = ? AND deleted_utc IS NULL",
            (platform.utc_now(), workout_id, athlete_id),
        ).rowcount
    )
