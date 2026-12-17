"""Planned sessions, calendar notes, dated goals, Planned vs done, and planned totals for the Calendar UI.

Keeps _calendar_view.py at its 279-line M1 state (docs/drafts/m2-planned-sessions.md section 11).
"""

from dataclasses import dataclass, field
from datetime import date

from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.science import api as science
from cyclotron.web import _calendar_view as cv

CATEGORIES = (
    ("workouts", "Workouts"),
    ("goals", "Goals"),
    ("notes", "Notes"),
    ("load", "Daily load"),
    ("weigh", "Weigh-ins"),
)


@dataclass
class PlannedCard:
    """One planned session on the grid or in the Day pop-up, paired with its matched ride if any."""

    session: calendar.Session
    ride: cv.Activity | None = None
    score: str | None = None
    score_label: str | None = None
    live: bool = False
    state: str | None = None

    @property
    def status(self) -> str:
        if self.ride is not None:
            return "Done"
        if self.session.missed:
            return "Missed"
        return "Planned"

    @property
    def compact_duration(self) -> str:
        """Compact duration for grid cards: '15:00+' when open-ended steps exist, else exact duration."""
        s = self.session
        if not s.open_steps:
            return s.duration
        return f"{science.clock(s.planned_s)}+" if s.planned_s else "Open"


@dataclass
class DayPlan:
    """Milestone 2 additions for one calendar day (kept separate from cv.Day)."""

    planned: list[PlannedCard] = field(default_factory=list)
    notes: list[dict] = field(default_factory=list)
    goals: list[str] = field(default_factory=list)


def execution_score(athlete_id: int, activity_id: int) -> tuple[str | None, str | None]:
    """(score text, label) from a ride's analysis bundle, or (None, None) when no score was computed."""
    found = analysis.bundle(athlete_id, activity_id)
    execution = (found[0].get("execution") if found else None) or {}
    if execution.get("mode") == "erg" and execution.get("completed_pct") is not None:
        return f"{science.dec(execution['completed_pct'], 0)}%", "Completed"
    if execution.get("score_pct") is not None:
        return f"{science.dec(execution['score_pct'], 0)}%", "Workout score"
    return None, None


def _goal_label(goal: dict) -> str:
    text = (goal.get("text") or "").strip()
    target = (goal.get("target") or "").strip()
    measure = (goal.get("measure") or "").strip()
    if text:
        return text
    if measure and target:
        return (
            f"{measure.replace('_', ' ').upper() if len(measure) <= 3 else measure.replace('_', ' ').title()}: {target}"
        )
    return target or measure or "Goal"


def dated_goals(athlete_id: int, start: date, end: date) -> dict[date, list[str]]:
    """Goals with a `by` date in [start, end], read directly from athletes.coach_profile() (single source of truth)."""
    sections = (athletes.coach_profile(athlete_id) or {}).get("sections") or {}
    items = (sections.get("goals_v2") or {}).get("goals") or (sections.get("goals") or {}).get("goals") or []
    out: dict[date, list[str]] = {}
    for g in items:
        raw_by = g.get("by")
        if not raw_by:
            continue
        try:
            d = date.fromisoformat(str(raw_by)[:10])
        except ValueError:
            continue
        if start <= d <= end:
            if g.get("event_name"):
                label = g["event_name"]
            elif g.get("kind") == "metric" and g.get("target_value") is not None:
                m = g.get("measure") or "Goal"
                m_lbl = m.upper() if len(m) <= 3 else m.replace("_", " ").title()
                label = f"{m_lbl}: {g['target_value']} W"
            else:
                label = _goal_label(g)
            out.setdefault(d, []).append(label)
    return out


def earliest_day(athlete_id: int, today: date) -> date:
    """Earliest stored day across M1 diary data and M2 planned sessions/notes."""
    base = cv.earliest_day(athlete_id, today)
    cal_earliest = calendar.earliest_date(athlete_id)
    return min(base, cal_earliest) if cal_earliest else base


def _build_card(athlete_id: int, s: calendar.Session, ride: cv.Activity | None, today: date) -> PlannedCard:
    score, score_label = execution_score(athlete_id, ride.id) if ride else (None, None)
    live = ride is None and date.fromisoformat(s.local_date) >= today
    state = "missed" if s.missed else None
    return PlannedCard(session=s, ride=ride, score=score, score_label=score_label, live=live, state=state)


def enrich_days(
    athlete_id: int,
    days: list[cv.Day],
    first: date,
    last: date,
    count_first: date,
    count_last: date,
    today: date,
) -> tuple[dict[date, DayPlan], list[calendar.Session]]:
    """Load sessions, notes, and dated goals for [first, last], merging matched rides out of day.activities.

    Returns (plan_by_day, counted_sessions). Matched rides are removed from day.activities so they render once as
    merged cycling cards, while the caller's `counted` list keeps all completed rides for totals.
    """
    all_sessions = calendar.sessions(athlete_id, first, last, today)
    all_notes = calendar.notes(athlete_id, first, last)
    goals_by_day = dated_goals(athlete_id, first, last)

    by_day: dict[date, DayPlan] = {d.day: DayPlan(goals=goals_by_day.get(d.day, [])) for d in days}
    for n in all_notes:
        d = date.fromisoformat(n["local_date"])
        if d in by_day:
            by_day[d].notes.append(n)

    day_acts = {d.day: d.activities for d in days}
    matched_ids: set[int] = set()
    for s in all_sessions:
        d = date.fromisoformat(s.local_date)
        if d not in by_day:
            continue
        ride = next((a for a in day_acts[d] if a.id == s.activity_id), None) if s.activity_id else None
        if ride is not None:
            matched_ids.add(ride.id)
        by_day[d].planned.append(_build_card(athlete_id, s, ride, today))

    if matched_ids:
        for d in days:
            d.activities = [a for a in d.activities if a.id not in matched_ids]

    counted_sessions = [s for s in all_sessions if count_first <= date.fromisoformat(s.local_date) <= count_last]
    return by_day, counted_sessions


def planned_seconds(sessions: list[calendar.Session], totals_sport: str | None) -> int:
    """Sum of timed intervals for planned cycling sessions, excluding missed sessions."""
    if totals_sport not in (None, "cycling"):
        return 0
    return sum(s.planned_s for s in sessions if not s.missed)


def format_totals_with_plan(totals: cv.Totals, planned_s: int) -> dict[str, str]:
    """Completed totals, with planned cycling time beside completed time whenever planned sessions exist."""
    base = cv.format_totals(totals)
    if planned_s > 0:
        base["time"] = f"{base['time']} ({science.clock(planned_s)} planned)"
    return base


def matchable_rides(athlete_id: int, on: date) -> list[tuple[int, str]]:
    """Unmatched cycling rides on `on` formatted as (activity_id, label) for Match forms."""
    out: list[tuple[int, str]] = []
    for r in calendar.rides_to_match(athlete_id, on):
        parts = [r.get("name") or "Cycling"]
        if r.get("timer_s"):
            parts.append(science.clock(r["timer_s"]))
        if r.get("distance_m"):
            parts.append(science.km(r["distance_m"]))
        out.append((r["id"], " · ".join(p for p in parts if p)))
    return out


def day_plan(athlete_id: int, on: date, today: date, acts: list[cv.Activity]) -> dict:
    """Planned vs done, notes, goals, and matchable rides for one day's Day pop-up."""
    day_sessions = calendar.sessions(athlete_id, on, on, today)
    acts_by_id = {a.id: a for a in acts}
    planned = [
        _build_card(athlete_id, s, acts_by_id.get(s.activity_id) if s.activity_id else None, today)
        for s in day_sessions
    ]
    can_match = on <= today and any(p.ride is None for p in planned)
    return {
        "planned": planned,
        "notes": calendar.notes(athlete_id, on, on),
        "goals": dated_goals(athlete_id, on, on).get(on, []),
        "rides": matchable_rides(athlete_id, on) if can_match else [],
    }
