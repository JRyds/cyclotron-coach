"""calendar: workout library, planned sessions, ride matching, calendar notes, and plan change log.

Every function takes athlete_id first (except pure model/figure helpers).
"""

# ruff: noqa: F401 - re-exports: every name imported here is part of the interface.

from cyclotron.calendar import _workout_store
from cyclotron.calendar._accept import Preview, Refused, Stale, accept, preview
from cyclotron.calendar._accept_plan import Plan, window
from cyclotron.calendar._archetypes import ARCHETYPES, archetype_menu, build_archetype
from cyclotron.calendar._changes import changes, latest_change_id
from cyclotron.calendar._check_steps import Problem, Repeat, Step, Workout, check_workout, new_workout, validate
from cyclotron.calendar._check_targets import Target
from cyclotron.calendar._consistency import consistency
from cyclotron.calendar._figures import (
    Bar,
    absolute,
    chart,
    duration_absolute,
    duration_text,
    flat_steps,
    planned_seconds,
    step_duration_text,
    target_text,
    total_time,
    workout_figures,
)
from cyclotron.calendar._limits import (
    CADENCE_RANGE,
    CHART_OPEN_S,
    DURATION_KINDS,
    FAMILY,
    HR_PCT_RANGE,
    HR_ZONES,
    MAX_STEP_KCAL,
    MAX_STEP_M,
    MAX_STEP_S,
    NAME_MAX,
    NON_ERG_MIN_S,
    NOTE_MAX,
    NOTES_MAX,
    POWER_PCT_RANGE,
    POWER_ZONES,
    REPEAT_COUNT_RANGE,
    STEP_TYPES,
    TARGET_KINDS,
    Z7_CEILING_W,
)
from cyclotron.calendar._matching import match, match_by_hand, rides_to_match, unmatch
from cyclotron.calendar._notes import add_note, delete_note, edit_note, note, notes
from cyclotron.calendar._sessions import (
    clear_future_coach_sessions,
    delete_workout,
    future_sessions,
    move,
    remove,
    save_workout,
    schedule,
)
from cyclotron.calendar._view import Session, earliest_date, session, sessions
from cyclotron.calendar._workout_store import Saved, Stored
from cyclotron.platform import api as platform

# fmt: off
__all__ = [
    "ARCHETYPES", "Bar", "CADENCE_RANGE", "CHART_OPEN_S", "DURATION_KINDS", "FAMILY", "HR_PCT_RANGE", "HR_ZONES", "MAX_STEP_KCAL",
    "MAX_STEP_M", "MAX_STEP_S", "NAME_MAX", "NON_ERG_MIN_S", "NOTES_MAX", "NOTE_MAX", "POWER_PCT_RANGE", "POWER_ZONES",
    "Plan", "Preview", "Problem", "REPEAT_COUNT_RANGE", "Refused", "Repeat", "STEP_TYPES", "Saved", "Session", "Stale",
    "Step", "Stored", "TARGET_KINDS", "Target", "Workout", "Z7_CEILING_W", "absolute", "accept", "add_note", "archetype_menu",
    "build_archetype", "changes",
    "chart", "check_workout", "clear_future_coach_sessions", "consistency", "delete_note", "delete_workout", "duplicate_workout", "duration_absolute",
    "duration_text", "earliest_date", "edit_note", "flat_steps", "future_sessions", "latest_change_id", "match",
    "match_by_hand", "move", "new_workout", "note", "notes", "planned_seconds", "preview", "remove", "rides_to_match",
    "save_workout", "schedule", "session", "sessions", "step_duration_text", "target_text", "total_time", "unmatch",
    "validate", "window", "workout", "workout_figures", "workouts",
]
# fmt: on


def workouts(athlete_id: int) -> list[Stored]:
    """The athlete's non-deleted workouts at their newest versions, most recently edited first."""
    with platform.connect() as conn:
        return _workout_store.library(conn, athlete_id)


def workout(athlete_id: int, workout_id: int) -> Stored | None:
    """One non-deleted workout at its newest version, or None."""
    with platform.connect() as conn:
        return _workout_store.get(conn, athlete_id, workout_id)


def duplicate_workout(athlete_id: int, workout_id: int) -> int | None:
    """Copy a workout's newest version as a new workout; returns the copy's id, or None."""
    with platform.connect() as conn:
        return _workout_store.duplicate(conn, athlete_id, workout_id)
