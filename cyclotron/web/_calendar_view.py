"""Calendar diary data and formatting (Milestone 1, ported from v1 calendar_view.py).

Pure read-only view logic: which days a Month or Week view covers, what stored activities, morning health
readings and weigh-ins each day holds, earliest stored day for navigation bounds, and period totals.
Reads only through activities, analysis, athletes, health and science api.py. No web code.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.health import api as health
from cyclotron.science import api as science

VIEWS = ("month", "week")
CATEGORIES = (("health", "Health"),)
SPORT_NAMES = {
    "cycling": "Cycling",
    "running": "Running",
    "walking": "Walking",
    "hiking": "Hiking",
    "swimming": "Swimming",
    "strength_training": "Strength",
}
STYLED = {"cycling", "running", "walking", "hiking", "strength_training"}
EARLIEST_FLOOR = date(2000, 1, 1)


def sport_key(sport: str | None, sub_sport: str | None) -> str:
    """The calendar's sport key: a strength sub-sport where Garmin gives one, else the FIT sport."""
    if sport == "training" and sub_sport not in (None, "generic"):
        return sub_sport
    return sport or "generic"


def sport_name(key: str) -> str:
    return SPORT_NAMES.get(key) or key.replace("_", " ").title()


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def period(view: str, anchor: date) -> tuple[date, date, date, date]:
    """(first day shown, last day shown, first counted day, last counted day) for a view around `anchor`."""
    if view == "week":
        first = week_start(anchor)
        return first, first + timedelta(days=6), first, first + timedelta(days=6)
    month_first = anchor.replace(day=1)
    month_last = (month_first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    return week_start(month_first), week_start(month_last) + timedelta(days=6), month_first, month_last


def step(view: str, anchor: date, direction: int) -> date:
    if view == "week":
        return week_start(anchor) + timedelta(days=7 * direction)
    month_first = anchor.replace(day=1)
    return (
        (month_first - timedelta(days=1)).replace(day=1)
        if direction < 0
        else (month_first + timedelta(days=32)).replace(day=1)
    )


def title(view: str, anchor: date) -> str:
    if view == "week":
        first, last = week_start(anchor), week_start(anchor) + timedelta(days=6)
        if first.month == last.month:
            return f"{first.day} – {last.day} {last:%B %Y}"
        if first.year == last.year:
            return f"{first.day} {first:%b} – {last.day} {last:%b %Y}"
        return f"{first.day} {first:%b %Y} – {last.day} {last:%b %Y}"
    return f"{anchor:%B %Y}"


def long_day(d: date) -> str:
    """Full date heading, cross-platform (no %-d): 'Thursday 11 December 2026'."""
    return f"{d:%A} {d.day} {d:%B %Y}"


def short_day(d: date) -> str:
    return f"{d:%A} {d.day} {d:%B}"


def week_heading(d: date) -> str:
    return f"{d.day} {d:%B}"


@dataclass
class Activity:
    """One stored activity as the calendar shows it."""

    id: int
    local_date: date
    sport: str
    title: str
    duration_s: float | None
    distance_m: float | None
    np_w: float | None = None
    avg_hr: float | None = None

    @property
    def style(self) -> str:
        return self.sport if self.sport in STYLED else "other"

    @property
    def detail_parts(self) -> list[str]:
        return [
            p for p in (science.km(self.distance_m), science.clock(self.duration_s) if self.duration_s else "") if p
        ]

    @property
    def detail(self) -> str:
        return " · ".join(self.detail_parts)

    @property
    def power_line(self) -> str:
        return f"{science.dec(self.np_w, 0)} W" if self.sport == "cycling" and self.np_w else ""

    @property
    def hr_line(self) -> str:
        return f"{science.dec(self.avg_hr, 0)} bpm" if self.sport != "cycling" and self.avg_hr else ""

    @property
    def avg_hr_text(self) -> str:
        return f"{science.dec(self.avg_hr, 0)} bpm" if self.avg_hr else ""


@dataclass
class MorningHealth:
    """Morning health figures stored for a day."""

    resting_hr: int | None = None
    hrv_ms: int | None = None
    sleep_s: int | None = None
    overnight_hr: int | None = None
    breathing_brpm: float | None = None
    steps: int | None = None

    @property
    def has_summary(self) -> bool:
        return any(v is not None for v in (self.resting_hr, self.hrv_ms, self.sleep_s))

    @property
    def compact_parts(self) -> list[str]:
        parts = [
            f"{science.dec(self.resting_hr, 0)} bpm" if self.resting_hr is not None else "",
            f"{science.dec(self.hrv_ms, 0)} ms" if self.hrv_ms is not None else "",
            science.hm(self.sleep_s) if self.sleep_s is not None else "",
        ]
        return [p for p in parts if p]

    @property
    def compact(self) -> str:
        return " · ".join(self.compact_parts)

    @property
    def week_lines(self) -> list[str]:
        lines = [
            f"RHR {science.dec(self.resting_hr, 0)} bpm" if self.resting_hr is not None else "",
            f"HRV {science.dec(self.hrv_ms, 0)} ms" if self.hrv_ms is not None else "",
            f"Sleep {science.hm(self.sleep_s)}" if self.sleep_s is not None else "",
        ]
        return [line for line in lines if line]


@dataclass
class Day:
    day: date
    in_period: bool
    today: bool
    activities: list[Activity] = field(default_factory=list)
    weight_kg: float | None = None
    health: MorningHealth | None = None

    @property
    def sr_label(self) -> str:
        return short_day(self.day)

    @property
    def weight_text(self) -> str:
        return f"{science.dec(self.weight_kg, 1)} kg" if self.weight_kg is not None else ""


@dataclass
class Totals:
    activities: int = 0
    distance_m: float = 0.0
    duration_s: float = 0.0


def _np(athlete_id: int, activity_id: int) -> float | None:
    found = analysis.bundle(athlete_id, activity_id)
    return ((found[0].get("cycling") or {}).get("np_w")) if found else None


def build_activity(athlete_id: int, row: dict) -> Activity:
    key = sport_key(row.get("sport"), row.get("sub_sport"))
    np_w = _np(athlete_id, row["id"]) if row.get("sport") == "cycling" else None
    return Activity(
        id=row["id"],
        local_date=date.fromisoformat(row["local_date"]),
        sport=key,
        title=row.get("name") or sport_name(key),
        duration_s=row.get("timer_s"),
        distance_m=row.get("distance_m"),
        np_w=np_w,
        avg_hr=row.get("avg_hr"),
    )


def morning_from(row: dict | None) -> MorningHealth | None:
    if not row:
        return None
    m = MorningHealth(
        resting_hr=row.get("resting_hr"),
        hrv_ms=row.get("hrv_overnight_ms"),
        sleep_s=row.get("sleep_s"),
        overnight_hr=row.get("overnight_hr"),
        breathing_brpm=row.get("breathing_brpm"),
        steps=row.get("steps"),
    )
    return m if any(v is not None for v in m.__dict__.values()) else None


def weights_between(athlete_id: int, first: date, last: date) -> dict[date, float]:
    out: dict[date, float] = {}
    for entry in athletes.history(athlete_id, "weight"):
        d = date.fromisoformat(entry["valid_from"])
        if first <= d <= last:
            out[d] = entry["value"]
    return out


def earliest_day(athlete_id: int, today: date) -> date:
    """Earliest stored day across activities, health readings and weigh-ins (or today if none)."""
    found: list[date] = []
    acts = activities.list(athlete_id)
    if acts:
        found.append(min(date.fromisoformat(a["local_date"]) for a in acts))
    h_rows = health.days(athlete_id, EARLIEST_FLOOR, today)
    if h_rows:
        found.append(date.fromisoformat(h_rows[0]["date"]))
    weights = athletes.history(athlete_id, "weight")
    if weights:
        found.append(date.fromisoformat(weights[0]["valid_from"]))
    return min(found) if found else today


def days(athlete_id: int, view: str, anchor: date, today: date) -> tuple[list[Day], list[Activity]]:
    """The days shown in a view, plus the activities inside the counted period (for totals)."""
    first, last, count_first, count_last = period(view, anchor)
    raw = list(reversed(activities.list(athlete_id, first.isoformat(), last.isoformat())))
    found = [build_activity(athlete_id, r) for r in raw]
    by_day: dict[date, list[Activity]] = {}
    for item in found:
        by_day.setdefault(item.local_date, []).append(item)
    health_by_day = {date.fromisoformat(r["date"]): morning_from(r) for r in health.days(athlete_id, first, last)}
    weight_by_day = weights_between(athlete_id, first, last)
    out, cur = [], first
    while cur <= last:
        out.append(
            Day(
                day=cur,
                in_period=count_first <= cur <= count_last,
                today=cur == today,
                activities=by_day.get(cur, []),
                weight_kg=weight_by_day.get(cur),
                health=health_by_day.get(cur),
            )
        )
        cur += timedelta(days=1)
    return out, [a for a in found if count_first <= a.local_date <= count_last]


def sports_present(items: list[Activity]) -> list[str]:
    return sorted({a.sport for a in items}, key=sport_name)


def totals(items: list[Activity], sport: str | None = None) -> Totals:
    chosen = [a for a in items if sport is None or a.sport == sport]
    return Totals(
        activities=len(chosen),
        distance_m=sum(a.distance_m or 0 for a in chosen),
        duration_s=sum(a.duration_s or 0 for a in chosen),
    )


def format_totals(t: Totals) -> dict[str, str]:
    return {"distance": f"{science.dec(t.distance_m / 1000, 2)} km", "time": science.clock(t.duration_s or 0)}
