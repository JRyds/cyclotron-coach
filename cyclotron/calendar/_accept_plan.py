"""Typed plan data model and planning window helper for calendar.accept and calendar.preview."""

import re
from datetime import date, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cyclotron.calendar._check_steps import Workout

MAX_CHANGES = 40
WORKOUT_KEY_RE = re.compile(r"^[A-Za-z0-9]{1,8}$")


def window(today: date) -> tuple[date, date]:
    """From today to next Sunday (Mon-Thu: 11-14 days), or the Sunday two weeks out on Fri-Sun (15-17 days)."""
    extra = 7 if today.weekday() >= 4 else 0
    return today, today + timedelta(days=13 - today.weekday() + extra)


class AddChange(BaseModel):
    """Schedule a new plan workout (by key) or an existing library workout on a day."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["add"] = "add"
    date: date
    workout: str | None = None
    library_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _exactly_one_workout_ref(self) -> "AddChange":
        if (self.workout is None) == (self.library_id is None):
            raise ValueError("An add change needs either a workout key or a library_id, not both.")
        return self


class MoveChange(BaseModel):
    """Move an existing current session to a new day."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["move"] = "move"
    session_id: int = Field(gt=0)
    date: date


class RemoveChange(BaseModel):
    """Remove an existing current session."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["remove"] = "remove"
    session_id: int = Field(gt=0)


Change = Annotated[AddChange | MoveChange | RemoveChange, Field(discriminator="kind")]


class OwnSession(BaseModel):
    """An athlete-placed session that the plan is allowed to move or remove, with a plain reason."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    session_id: int = Field(gt=0)
    reason: str = Field(min_length=1, max_length=200)


class Plan(BaseModel):
    """A proposed set of calendar changes, plain data with no dependency on coach."""

    model_config = ConfigDict(extra="forbid")

    window_from: date
    window_to: date
    workouts: dict[str, Workout] = Field(default_factory=dict)
    changes: list[Change] = Field(default_factory=list)
    own_sessions: list[OwnSession] = Field(default_factory=list)

    @model_validator(mode="after")
    def _plan_rules(self) -> "Plan":
        if self.window_to < self.window_from:
            raise ValueError("The plan window end cannot be before its start.")
        if len(self.changes) > MAX_CHANGES:
            raise ValueError(f"A plan can have at most {MAX_CHANGES} changes.")
        for key in self.workouts:
            if not WORKOUT_KEY_RE.match(key):
                raise ValueError(f"Workout key '{key}' must be 1 to 8 letters or digits.")
        used_keys: set[str] = set()
        seen_sessions: set[int] = set()
        for change in self.changes:
            if isinstance(change, AddChange):
                if change.workout is not None:
                    if change.workout not in self.workouts:
                        raise ValueError(f"Workout key '{change.workout}' is not in the plan's workouts.")
                    used_keys.add(change.workout)
            else:
                if change.session_id in seen_sessions:
                    raise ValueError(f"Session {change.session_id} appears in more than one change.")
                seen_sessions.add(change.session_id)
        unused = [k for k in self.workouts if k not in used_keys]
        if unused:
            raise ValueError(f"Unused workout key(s): {', '.join(unused)}.")
        own_ids: set[int] = set()
        for item in self.own_sessions:
            if item.session_id in own_ids:
                raise ValueError(f"Session {item.session_id} is listed more than once in own_sessions.")
            own_ids.add(item.session_id)
        return self
