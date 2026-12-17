"""Workout, step, and repeat models and athlete-specific validation rules (v1 workouts.py, annex C.17.2 & E.24)."""

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cyclotron.activities import api as activities
from cyclotron.calendar._check_targets import Target
from cyclotron.calendar._limits import (
    DURATION_KINDS,
    FAMILY,
    HR_PCT_RANGE,
    MAX_STEP_KCAL,
    MAX_STEP_M,
    MAX_STEP_S,
    NAME_MAX,
    NON_ERG_MIN_S,
    NOTE_MAX,
    NOTES_MAX,
    POWER_PCT_RANGE,
    REPEAT_COUNT_RANGE,
)


def duration_column(kind: str) -> str | None:
    """The column holding a duration kind's value; None for the lap button."""
    return {
        "time": "duration_s",
        "distance": "duration_m",
        "calories": "duration_kcal",
        "hr_below": "duration_pct",
        "hr_above": "duration_pct",
        "power_below": "duration_pct",
        "power_above": "duration_pct",
    }.get(kind)


class Step(BaseModel):
    """One workout step: its type, duration, primary and secondary targets and note."""

    model_config = ConfigDict(extra="forbid")

    item: Literal["step"] = "step"
    type: Literal["warmup", "active", "recover", "rest", "cooldown", "other"]
    duration_kind: Literal[
        "time", "distance", "lap_press", "calories", "hr_below", "hr_above", "power_below", "power_above"
    ]
    duration_s: int | None = None
    duration_m: int | None = None
    duration_kcal: int | None = None
    duration_pct: int | None = None
    target: Target = Field(default_factory=Target)
    secondary: Target = Field(default_factory=Target)
    note: str = Field("", max_length=NOTE_MAX)

    @model_validator(mode="after")
    def _duration_and_targets(self) -> "Step":
        given = {
            "duration_s": self.duration_s,
            "duration_m": self.duration_m,
            "duration_kcal": self.duration_kcal,
            "duration_pct": self.duration_pct,
        }
        column = duration_column(self.duration_kind)
        if any(v is not None for k, v in given.items() if k != column):
            raise ValueError(f"A {DURATION_KINDS[self.duration_kind]} step takes only its own length.")
        value = given.get(column) if column else None
        if self.duration_kind == "time" and (value is None or not 1 <= value <= MAX_STEP_S):
            raise ValueError("Enter a time from 0:01 to 23:59:59.")
        if self.duration_kind == "distance" and (value is None or not 1 <= value <= MAX_STEP_M):
            raise ValueError("Enter a distance of at least 1 m.")
        if self.duration_kind == "calories" and (value is None or not 1 <= value <= MAX_STEP_KCAL):
            raise ValueError("Enter at least 1 calorie.")
        if self.duration_kind in ("hr_below", "hr_above"):
            low, high = HR_PCT_RANGE
            if value is None or not low <= value <= high:
                raise ValueError(f"Enter a heart rate from {low} to {high}% of max heart rate.")
        if self.duration_kind in ("power_below", "power_above"):
            low, high = POWER_PCT_RANGE
            if value is None or not low <= value <= high:
                raise ValueError(f"Enter a power from {low} to {high}% of FTP.")
        if self.type == "rest" and (self.target.is_range or self.secondary.is_range):
            raise ValueError("A rest step has no target.")
        if self.secondary.is_range:
            if not self.target.is_range:
                raise ValueError("A secondary target needs a primary target.")
            if FAMILY[self.secondary.kind] == FAMILY[self.target.kind]:
                raise ValueError("The secondary target must be of a different kind from the primary.")
        return self

    @property
    def targets(self) -> list[Target]:
        """The step's set targets, primary first."""
        return [t for t in (self.target, self.secondary) if t.is_range]


class Repeat(BaseModel):
    """A set of steps repeated a number of times (one repeat level only)."""

    model_config = ConfigDict(extra="forbid")

    item: Literal["repeat"] = "repeat"
    count: int = Field(ge=REPEAT_COUNT_RANGE[0], le=REPEAT_COUNT_RANGE[1])
    skip_last_recover: bool = False
    steps: list[Step] = Field(min_length=1)

    @model_validator(mode="after")
    def _skip_needs_a_recover(self) -> "Repeat":
        if self.skip_last_recover and self.steps[-1].type not in ("recover", "rest"):
            raise ValueError("Skip Last Recover needs a recover or rest step at the end of the repeat.")
        return self


Item = Annotated[Step | Repeat, Field(discriminator="item")]


class Workout(BaseModel):
    """A cycling workout: name, notes, intent and its steps and repeats."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=NAME_MAX)
    notes: str = Field("", max_length=NOTES_MAX)
    intent: str | None = None
    items: list[Item] = Field(min_length=1)

    @model_validator(mode="after")
    def _known_intent(self) -> "Workout":
        if self.intent is not None and self.intent not in activities.LABELS:
            raise ValueError("Choose a valid workout intent or test.")
        return self


def new_workout() -> Workout:
    """Connect's defaults for a new cycling workout: warm-up and cool-down on lap press, one 20:00 Bike step."""
    return Workout(
        name="Cycling Workout",
        items=[
            Step(type="warmup", duration_kind="lap_press"),
            Step(type="active", duration_kind="time", duration_s=1200),
            Step(type="cooldown", duration_kind="lap_press"),
        ],
    )


@dataclass
class Problem:
    """A rule the workout breaks for this athlete. item and step locate it (step None: the item itself)."""

    item: int | None
    step: int | None
    message: str


def athlete_problems(workout: Workout, erg_on: bool) -> list[Problem]:
    """Rules that depend on the athlete: the 3-minute minimum without ERG (no short timed, distance or calorie steps)."""
    if erg_on:
        return []
    out = []
    for i, item in enumerate(workout.items):
        steps = [(None, item)] if isinstance(item, Step) else list(enumerate(item.steps))
        for j, step in steps:
            if step.duration_kind == "time" and step.duration_s < NON_ERG_MIN_S:
                out.append(
                    Problem(
                        i,
                        j,
                        "Without ERG every step must last at least 3 minutes. "
                        "Use longer efforts and recoveries, not steps without a target.",
                    )
                )
            elif step.duration_kind in ("distance", "calories"):
                out.append(
                    Problem(
                        i,
                        j,
                        "Without ERG every step must last at least 3 minutes. "
                        "Use time steps of 3 minutes or more, not distance or calories.",
                    )
                )
    return out


def validate(data: dict | Workout, erg_on: bool) -> tuple[Workout | None, list[dict], list[Problem]]:
    """Model errors (Pydantic's list) and athlete rule problems for submitted data."""
    if isinstance(data, Workout):
        return data, [], athlete_problems(data, erg_on)
    try:
        workout = Workout.model_validate(data)
    except ValidationError as exc:
        return None, exc.errors(include_url=False, include_input=False), []
    return workout, [], athlete_problems(workout, erg_on)


def check_workout(draft: dict | Workout, erg_on: bool) -> list[Problem]:
    """Validate a workout draft and return a flat list of Problems (empty if valid)."""
    workout, errors, problems = validate(draft, erg_on)
    if workout is not None:
        return problems
    out = []
    for e in errors:
        loc = e["loc"]
        item = loc[1] if len(loc) >= 2 and loc[0] == "items" and isinstance(loc[1], int) else None
        step = loc[4] if len(loc) >= 5 and loc[3] == "steps" and isinstance(loc[4], int) else None
        out.append(Problem(item, step, e["msg"].removeprefix("Value error, ")))
    return out
