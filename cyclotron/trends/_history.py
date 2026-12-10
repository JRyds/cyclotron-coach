"""The athlete's history as the daily trends read it (v1 trends._history), from the other modules' interfaces:
stored bundles, labels and tag checks, health days, weigh-ins and dated values."""

from dataclasses import dataclass, field
from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.health import api as health

AEROBIC_TAG = "endurance"  # v1 progress.py: only rides the athlete labels Endurance count for the aerobic trends
HEALTH_KEYS = {"hrv": "hrv_overnight_ms", "rhr": "resting_hr", "sleep": "sleep_s", "overnight_hr": "overnight_hr",
               "breathing": "breathing_brpm", "steps": "steps"}  # fmt: skip


@dataclass
class EnduranceRide:
    day: date
    ef: float | None
    minutes: list = field(default_factory=list)  # [heart rate, power] per minute


@dataclass
class History:
    first_day: date | None = None
    activity_days: list[date] = field(default_factory=list)
    load_by_day: dict[date, float] = field(default_factory=dict)
    session_rpe_by_day: dict[date, float] = field(default_factory=dict)
    bands: list[tuple[date, float, float, float]] = field(default_factory=list)
    endurance: list[EnduranceRide] = field(default_factory=list)
    best_20min: list[tuple[date, int]] = field(default_factory=list)
    health: dict[date, dict] = field(default_factory=dict)
    weight: dict[date, float] = field(default_factory=dict)


def _minutes(bundle: dict) -> float | None:
    s = bundle.get("session") or {}
    t = s.get("total_timer_time_s")
    return t / 60 if t else None


def load(athlete_id: int) -> History:
    h = History()
    for item in sorted(activities.list(athlete_id), key=lambda a: a["start_utc"]):
        bundles = [b for b in analysis.bundle(athlete_id, item["id"]) if not b.get("error")]
        if not bundles:
            continue
        day = date.fromisoformat(item["local_date"])
        h.activity_days.append(day)
        trimps = [t for b in bundles if (t := b["hr"].get("trimp")) is not None]
        h.load_by_day[day] = h.load_by_day.get(day, 0.0) + (sum(trimps) if trimps else 0.0)
        given = activities.get_input(athlete_id, item["id"])
        if not trimps and given.get("rpe"):  # D2 section 4: session RPE for activities without heart rate
            minutes = sum(m for b in bundles if (m := _minutes(b)))
            h.session_rpe_by_day[day] = h.session_rpe_by_day.get(day, 0.0) + given["rpe"] * minutes
        for b in bundles:
            if b.get("bands"):
                h.bands.append((day, b["bands"]["low_s"], b["bands"]["high_s"], b["bands"]["above_s"]))
            best = {p["duration_s"]: p["watts"] for p in (b.get("cycling") or {}).get("best_power", [])}
            if best.get(1200):
                h.best_20min.append((day, best[1200]))
        if given.get("label") == AEROBIC_TAG and analysis.tag_check(athlete_id, item["id"])["counts"]:
            for b in bundles:
                c = b.get("cycling")
                if c:
                    h.endurance.append(EnduranceRide(day, c.get("efficiency_factor"),
                                                     [[hr, w] for _, (hr, w) in c.get("hr_minutes", [])]))  # fmt: skip
    h.activity_days.sort()
    h.first_day = h.activity_days[0] if h.activity_days else None
    if h.first_day:
        for d in health.days(athlete_id, h.first_day - timedelta(days=365), date.max):
            h.health[date.fromisoformat(d["date"])] = {k: d.get(col) for k, col in HEALTH_KEYS.items()}
    for w in athletes.history(athlete_id, "weight"):
        if w.get("source") == "weigh_in":
            h.weight[date.fromisoformat(w["valid_from"])] = w["value"]  # the day's last one wins
    return h
