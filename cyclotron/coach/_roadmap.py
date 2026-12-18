"""Stored multi-week Training Block Roadmap (docs/d2/training-blocks-and-library.md §1).

Tier 1 planning state: Base -> Build -> Specificity -> Taper (or Maintenance / Performance-target
retest cycles) stored per athlete, feeding Tier 2's rolling 2-week Calendar plan.
"""

import json
import re
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.platform import api as platform

PHASES = ("base", "build", "specificity", "taper", "deload", "maintenance", "retest")
LOAD_DIRECTIONS = ("build", "hold", "deload", "taper")
DISCIPLINES = (*athletes.EVENT_TYPES, "figure", "maintenance")
_ARCH_REF_RE = re.compile(r"^([a-z0-9_]+)(?::L([1-4]))?$")


class RoadmapWeek(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    week_start: date
    phase: Literal[PHASES]
    block_label: str = Field(min_length=1, max_length=40)
    week_in_block: int = Field(ge=1, le=16)
    block_weeks: int = Field(ge=1, le=16)
    focus: str = Field(min_length=1, max_length=160)
    load_direction: Literal[LOAD_DIRECTIONS]
    key_archetypes: list[str] = Field(default_factory=list, max_length=4)

    @model_validator(mode="after")
    def _check_week(self) -> "RoadmapWeek":
        if self.week_start.weekday() != 0:
            raise ValueError(f"week_start {self.week_start.isoformat()} must be a Monday")
        if self.week_in_block > self.block_weeks:
            raise ValueError("week_in_block cannot exceed block_weeks")
        for ref in self.key_archetypes:
            m = _ARCH_REF_RE.match(ref)
            if not m or m.group(1) not in calendar.ARCHETYPES:
                raise ValueError(f"unknown archetype reference {ref!r}")
        return self


class Roadmap(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    goal_label: str = Field(min_length=1, max_length=80)
    goal_date: date | None = None
    discipline: Literal[DISCIPLINES] | None = None
    weeks: list[RoadmapWeek] = Field(min_length=1, max_length=26)

    @model_validator(mode="after")
    def _check_weeks_order(self) -> "Roadmap":
        starts = [w.week_start for w in self.weeks]
        if starts != sorted(set(starts)):
            raise ValueError("roadmap weeks must be unique and in chronological order")
        return self


def check(content: dict) -> tuple[dict | None, list[str]]:
    """Validate a roadmap card content dict; returns (normalized dict, problems)."""
    try:
        parsed = Roadmap.model_validate(content)
    except ValidationError as exc:
        msgs = [
            f"{'.'.join(map(str, e.get('loc', ()))) or 'roadmap'}: {e['msg'].removeprefix('Value error, ')}"
            for e in exc.errors(include_url=False, include_input=False)
        ]
        return None, msgs
    return parsed.model_dump(mode="json"), []


def save(athlete_id: int, content: dict, action_id: int | None = None) -> int:
    """Activate a validated roadmap for one athlete, superseding any earlier active roadmap."""
    norm, problems = check(content)
    if problems or norm is None:
        raise ValueError("; ".join(problems))
    now = platform.utc_now()
    with platform.connect() as conn:
        conn.execute(
            "UPDATE coach_roadmaps SET status = 'superseded', superseded_utc = ? "
            "WHERE athlete_id = ? AND status = 'active'",
            (now, athlete_id),
        )
        cur = conn.execute(
            "INSERT INTO coach_roadmaps (athlete_id, goal_label, goal_date, discipline, weeks_json, "
            "status, action_id, created_utc) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)",
            (
                athlete_id,
                norm["goal_label"],
                norm["goal_date"],
                norm["discipline"],
                json.dumps(norm["weeks"], separators=(",", ":")),
                action_id,
                now,
            ),
        )
        return int(cur.lastrowid)


def supersede_before(athlete_id: int, cutoff_utc: str) -> int:
    """Supersede any active roadmap created before cutoff_utc (profile / Main Goal change)."""
    now = platform.utc_now()
    with platform.connect() as conn:
        cur = conn.execute(
            "UPDATE coach_roadmaps SET status = 'superseded', superseded_utc = ? "
            "WHERE athlete_id = ? AND status = 'active' AND created_utc < ?",
            (now, athlete_id, cutoff_utc),
        )
        return cur.rowcount


def clear_all(athlete_id: int) -> int:
    """Delete all stored roadmaps for one athlete (Start again)."""
    with platform.connect() as conn:
        return conn.execute("DELETE FROM coach_roadmaps WHERE athlete_id = ?", (athlete_id,)).rowcount


def active(athlete_id: int) -> dict | None:
    """The athlete's active roadmap, or None (superseding stale roadmaps older than profile_start)."""
    cutoff = athletes.profile_start(athlete_id)
    if cutoff:
        supersede_before(athlete_id, cutoff)
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT * FROM coach_roadmaps WHERE athlete_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
            (athlete_id,),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "action_id": row["action_id"],
        "goal_label": row["goal_label"],
        "goal_date": row["goal_date"],
        "discipline": row["discipline"],
        "weeks": json.loads(row["weeks_json"]),
        "created_utc": row["created_utc"],
    }


def for_plan(athlete_id: int, today: date) -> dict | None:
    """Compact active-roadmap summary for plan.roadmap (~120 tokens): current/next week + upcoming blocks."""
    rm = active(athlete_id)
    if rm is None:
        return None
    this_mon = today - timedelta(days=today.weekday())
    next_mon = this_mon + timedelta(days=7)
    third_mon = this_mon + timedelta(days=14)
    weeks = rm["weeks"]
    current = next((w for w in weeks if w["week_start"] == this_mon.isoformat()), None)
    following = next((w for w in weeks if w["week_start"] == next_mon.isoformat()), None)
    third = next((w for w in weeks if w["week_start"] == third_mon.isoformat()), None) if today.weekday() >= 4 else None
    upcoming: list[dict] = []
    for w in weeks:
        if w["week_start"] >= this_mon.isoformat():
            if not upcoming or upcoming[-1]["block"] != w["block_label"]:
                upcoming.append({"block": w["block_label"], "phase": w["phase"], "starts": w["week_start"]})
    out: dict = {
        "goal": rm["goal_label"],
        "goal_date": rm["goal_date"],
        "discipline": rm["discipline"],
        "this_week": current,
        "next_week": following,
        "upcoming_blocks": upcoming[:6],
    }
    if third is not None:
        out["week_after_next"] = third
    if rm["goal_date"]:
        days_left = (date.fromisoformat(rm["goal_date"]) - today).days
        if days_left >= 0:
            out["weeks_to_goal"] = round(days_left / 7, 1)
    return out
