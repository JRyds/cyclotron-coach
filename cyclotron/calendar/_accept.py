"""Atomic plan acceptance and read-only preview for coach plan cards (no AI, no coach import)."""

import sqlite3
from dataclasses import dataclass, field
from datetime import date

from pydantic import ValidationError

from cyclotron.athletes import api as athletes
from cyclotron.calendar import _changes, _figures, _sessions, _workout_store
from cyclotron.calendar._accept_plan import AddChange, MoveChange, Plan, window
from cyclotron.calendar._check_steps import Workout, check_workout
from cyclotron.platform import api as platform

STALE_MESSAGE = "Your calendar changed since the coach wrote this. Ask the coach again."


class Stale(Exception):
    """The athlete's calendar changed after the plan card was written."""


class Refused(Exception):
    """The plan failed one or more calendar checks."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = list(problems)
        super().__init__(" ".join(self.problems))


@dataclass
class AddedPreview:
    """One session a plan would add."""

    date: date
    name: str
    intent: str | None
    duration: str
    workout: Workout


@dataclass
class MovedPreview:
    """One session a plan would move."""

    session_id: int
    from_date: date
    to_date: date
    name: str
    intent: str | None
    duration: str
    workout: Workout
    own_session: bool
    reason: str | None


@dataclass
class RemovedPreview:
    """One session a plan would remove."""

    session_id: int
    date: date
    name: str
    intent: str | None
    duration: str
    workout: Workout
    own_session: bool
    reason: str | None


@dataclass
class Preview:
    """Read-only result of checking a plan: problems if refused, or the added/moved/removed lists."""

    problems: list[str] = field(default_factory=list)
    added: list[AddedPreview] = field(default_factory=list)
    moved: list[MovedPreview] = field(default_factory=list)
    removed: list[RemovedPreview] = field(default_factory=list)


def _in_window(day: date, today: date, plan: Plan) -> bool:
    return today <= day and plan.window_from <= day <= plan.window_to


def _inspect(
    conn: sqlite3.Connection,
    athlete_id: int,
    raw_plan: Plan | dict,
    today: date,
) -> tuple[Plan | None, Preview, dict[int, sqlite3.Row]]:
    if isinstance(raw_plan, Plan):
        plan = raw_plan
    else:
        try:
            plan = Plan.model_validate(raw_plan)
        except ValidationError as exc:
            problems = [
                e["msg"].removeprefix("Value error, ") for e in exc.errors(include_url=False, include_input=False)
            ]
            return None, Preview(problems=problems), {}

    problems: list[str] = []
    added: list[AddedPreview] = []
    moved: list[MovedPreview] = []
    removed: list[RemovedPreview] = []
    session_rows: dict[int, sqlite3.Row] = {}

    _, win_end = window(today)
    if plan.window_from < today:
        problems.append(f"Plan window cannot start before {today.isoformat()}.")
    if plan.window_to > win_end:
        problems.append(f"Plan window cannot end after {win_end.isoformat()}.")

    erg_on = bool(athletes.settings_on(athlete_id, today).get("erg"))
    for key, workout in plan.workouts.items():
        for prob in check_workout(workout, erg_on):
            problems.append(f"Workout {key} ({workout.name}): {prob.message}")

    own_reasons = {item.session_id: item.reason for item in plan.own_sessions}
    touched_ids = {c.session_id for c in plan.changes if not isinstance(c, AddChange)}
    for item in plan.own_sessions:
        if item.session_id not in touched_ids:
            problems.append(f"Listed own session {item.session_id} is not moved or removed by this plan.")

    for change in plan.changes:
        if isinstance(change, AddChange):
            if not _in_window(change.date, today, plan):
                problems.append(f"Added session on {change.date.isoformat()} is outside the plan window.")
            if change.workout is not None:
                workout = plan.workouts[change.workout]
            else:
                stored = _workout_store.get(conn, athlete_id, change.library_id)
                if stored is None:
                    problems.append(f"Library workout {change.library_id} was not found.")
                    continue
                workout = stored.workout
            added.append(
                AddedPreview(
                    date=change.date,
                    name=workout.name,
                    intent=workout.intent,
                    duration=_figures.duration_text(workout),
                    workout=workout,
                )
            )
            continue

        row = conn.execute(
            "SELECT * FROM calendar_sessions WHERE id = ? AND athlete_id = ? AND replaced_utc IS NULL",
            (change.session_id, athlete_id),
        ).fetchone()
        if row is None:
            problems.append(f"Session {change.session_id} is not a current session on this calendar.")
            continue
        session_rows[change.session_id] = row

        if _sessions._is_matched(conn, change.session_id):
            problems.append(f"Session {change.session_id} is matched to a ride and cannot be changed.")

        old_date = date.fromisoformat(row["local_date"])
        if old_date < today:
            problems.append(f"Past session {change.session_id} on {old_date.isoformat()} cannot be changed.")
        elif not _in_window(old_date, today, plan):
            problems.append(f"Session {change.session_id} on {old_date.isoformat()} is outside the plan window.")

        if isinstance(change, MoveChange) and not _in_window(change.date, today, plan):
            problems.append(
                f"New date {change.date.isoformat()} for session {change.session_id} is outside the plan window."
            )

        is_own = row["source"] == "athlete"
        reason = own_reasons.get(change.session_id)
        if is_own and reason is None:
            problems.append(
                f"Your own session {change.session_id} on {old_date.isoformat()} needs a reason to be changed."
            )

        workout = _workout_store.load_version(conn, row["workout_version_id"])
        duration = _figures.duration_text(workout)
        if isinstance(change, MoveChange):
            moved.append(
                MovedPreview(
                    session_id=change.session_id,
                    from_date=old_date,
                    to_date=change.date,
                    name=workout.name,
                    intent=workout.intent,
                    duration=duration,
                    workout=workout,
                    own_session=is_own,
                    reason=reason if is_own else None,
                )
            )
        else:
            removed.append(
                RemovedPreview(
                    session_id=change.session_id,
                    date=old_date,
                    name=workout.name,
                    intent=workout.intent,
                    duration=duration,
                    workout=workout,
                    own_session=is_own,
                    reason=reason if is_own else None,
                )
            )

    if problems:
        return plan, Preview(problems=problems), session_rows
    return plan, Preview(added=added, moved=moved, removed=removed), session_rows


def preview(athlete_id: int, plan: Plan | dict, today: date) -> Preview:
    """Check a proposed plan without writing anything and return problems or preview lists."""
    with platform.connect() as conn:
        _, result, _ = _inspect(conn, athlete_id, plan, today)
        return result


def accept(
    athlete_id: int,
    plan: Plan | dict,
    today: date,
    coach_action_id: int,
    base_change_id: int,
) -> list[int]:
    """Apply a whole proposed plan in one transaction, or raise Stale/Refused and write nothing."""
    if not isinstance(coach_action_id, int) or isinstance(coach_action_id, bool) or coach_action_id <= 0:
        raise ValueError("coach_action_id must be a positive integer.")
    with platform.connect() as conn:
        if _changes.latest_change_id_conn(conn, athlete_id) > base_change_id:
            raise Stale(STALE_MESSAGE)
        parsed, checked, session_rows = _inspect(conn, athlete_id, plan, today)
        if checked.problems or parsed is None:
            raise Refused(checked.problems)
        saved_workouts = {
            key: _workout_store.save(conn, athlete_id, workout, None, "coach").workout_id
            for key, workout in parsed.workouts.items()
        }
        created: list[int] = []
        for change in parsed.changes:
            if isinstance(change, AddChange):
                wid = saved_workouts[change.workout] if change.workout is not None else change.library_id
                created.append(
                    _sessions._schedule_conn(
                        conn,
                        athlete_id,
                        wid,
                        change.date,
                        source="coach",
                        via="coach_card",
                        coach_action_id=coach_action_id,
                    )
                )
            elif isinstance(change, MoveChange):
                old_source = session_rows[change.session_id]["source"]
                new_id = _sessions._move_conn(
                    conn,
                    athlete_id,
                    change.session_id,
                    change.date,
                    session_source=old_source,
                    log_source="coach",
                    via="coach_card",
                    coach_action_id=coach_action_id,
                )
                if new_id != change.session_id:
                    created.append(new_id)
            else:
                _sessions._remove_conn(
                    conn,
                    athlete_id,
                    change.session_id,
                    source="coach",
                    via="coach_card",
                    coach_action_id=coach_action_id,
                )
        return created
