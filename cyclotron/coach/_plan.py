"""Typed coach plan model and conversion to calendar.Plan + stored proposal shape (M3 slice 3)."""

import re
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cyclotron.calendar import api as calendar

WORKOUT_KEY_RE = re.compile(r"^w[1-9][0-9]?$")


class PlanWindow(BaseModel):
    """The inclusive date range the coach's plan covers."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_: date = Field(alias="from")
    to: date

    @model_validator(mode="after")
    def _order(self) -> "PlanWindow":
        if self.to < self.from_:
            raise ValueError("The plan window end cannot be before its start.")
        return self


class RideBasis(BaseModel):
    """A week backed by a ride from the last 6 weeks."""

    model_config = ConfigDict(extra="forbid")

    ride: int = Field(gt=0)


class TypicalWeekBasis(BaseModel):
    """A week backed by the athlete's typical week when no ride was logged in the last 6 weeks."""

    model_config = ConfigDict(extra="forbid")

    typical_week: Literal[True]


WeekBasis = RideBasis | TypicalWeekBasis


class PlanWeek(BaseModel):
    """One ISO week (Monday start) in the coach's plan, with its reason, basis and cited figures."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    start: date
    reason: str = Field(min_length=1, max_length=300)
    basis: WeekBasis
    figures: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _monday(self) -> "PlanWeek":
        if self.start.weekday() != 0:
            raise ValueError(f"Week start {self.start.isoformat()} must be a Monday.")
        return self


class AddChange(BaseModel):
    """Add a new plan workout (by key) or an existing library workout on a day."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["add"] = "add"
    date: date
    workout: str | None = None
    library_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _exactly_one_ref(self) -> "AddChange":
        if (self.workout is None) == (self.library_id is None):
            raise ValueError("An add change needs either a workout key or a library_id, not both.")
        return self


class MoveChange(BaseModel):
    """Move an existing planned session to a new day."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["move"] = "move"
    session_id: int = Field(gt=0)
    date: date


class RemoveChange(BaseModel):
    """Remove an existing planned session."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["remove"] = "remove"
    session_id: int = Field(gt=0)


PlanChange = Annotated[AddChange | MoveChange | RemoveChange, Field(discriminator="kind")]


class OwnSession(BaseModel):
    """An athlete-placed session that the plan asks to move or remove, with a plain reason."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    session_id: int = Field(gt=0)
    reason: str = Field(min_length=1, max_length=200)


class CoachPlan(BaseModel):
    """The typed plan JSON sent by the coach in Action.content."""

    model_config = ConfigDict(extra="forbid")

    window: PlanWindow
    weeks: list[PlanWeek] = Field(min_length=1)
    workouts: dict[str, calendar.Workout] = Field(default_factory=dict)
    changes: list[PlanChange] = Field(default_factory=list)
    own_sessions: list[OwnSession] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_weeks(self) -> "CoachPlan":
        for key in self.workouts:
            if not WORKOUT_KEY_RE.match(key):
                raise ValueError(f"Workout key '{key}' must be w1 to w99.")
        seen: set[date] = set()
        for w in self.weeks:
            if w.start in seen:
                raise ValueError(f"Week starting {w.start.isoformat()} is listed more than once.")
            seen.add(w.start)
        return self


def to_calendar_plan(coach_plan: CoachPlan) -> tuple[calendar.Plan, list[dict]]:
    """Convert a CoachPlan into a calendar.Plan plus its JSON-ready week reason records."""
    cal_plan = calendar.Plan.model_validate(
        {
            "window_from": coach_plan.window.from_,
            "window_to": coach_plan.window.to,
            "workouts": {k: w.model_dump() for k, w in coach_plan.workouts.items()},
            "changes": [c.model_dump() for c in coach_plan.changes],
            "own_sessions": [o.model_dump() for o in coach_plan.own_sessions],
        }
    )
    weeks = [w.model_dump(mode="json") for w in coach_plan.weeks]
    return cal_plan, weeks


def build_proposal(summary: str, reason: str, coach_plan: CoachPlan, base_change_id: int) -> dict:
    """Build the stored proposal_json shape for a plan card (app sets base_change_id, never the coach)."""
    cal_plan, weeks = to_calendar_plan(coach_plan)
    return {
        "summary": summary,
        "reason": reason,
        "content": {
            "plan": cal_plan.model_dump(mode="json"),
            "weeks": weeks,
        },
        "base_change_id": base_change_id,
    }
