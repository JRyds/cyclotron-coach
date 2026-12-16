"""The pieces of a coach package that come from other modules (D2 section 12, D3 section 7.2).

Everything is read through other modules' interfaces and kept as they store it, so the coach cites the app's own
figures by their dotted path. Nothing here works out a new figure.
"""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.dataprofile import api as dataprofile
from cyclotron.health import api as health
from cyclotron.trends import api as trends

MORNINGS = 14  # D3 7.2 part 3
LOAD_DAYS = 42  # "load for 6 weeks"
RECENT_ACTIVITIES = 5  # v1 coach_package: comparable activities sent
SAME_WORKOUT_LIMIT = 3  # v1 coach_package
RECENT_NOTES = 5  # v1 coach_package
RECENT_THREADS = 5  # v1 coach_messages
KEY_RECORD_SECONDS = (5, 60, 300, 1200, 3600, 7200, 14400, 21600)  # D2 12 part 8 (v1 coach_package)
RECORD_NAMES = {"all": "all time", "90d": "last 90 days", "6w": "last 6 weeks"}  # v1: the scope of a record
MORNING_KEYS = ("resting_hr", "hrv_overnight_ms", "sleep_s", "overnight_hr", "breathing_brpm", "steps")
LOAD_KEYS = ("date", "trimp", "load_7d", "usual_load", "fitness", "fatigue", "form")
DROPPED = ("hr_minutes",)  # per-minute rows: the ride's sections and parts carry what the coach reads


def mornings(athlete_id: int, day: date) -> dict:
    """The last 14 mornings up to the day, and the athlete's usual range over 60 days (dataprofile)."""
    rows = health.days(athlete_id, day - timedelta(days=MORNINGS - 1), day)
    days = [{"date": r["date"], **{k: r.get(k) for k in MORNING_KEYS}} for r in rows]
    return {"days": days, "usual": (dataprofile.as_of(athlete_id, day).get("recovery") or {})}


def load(athlete_id: int, day: date) -> list[dict]:
    rows = trends.series(athlete_id, day - timedelta(days=LOAD_DAYS - 1), day)
    return [{k: r.get(k) for k in LOAD_KEYS} for r in rows]


def profile(athlete_id: int, day: date) -> dict:
    """The data profile as of the day, power records trimmed to 8 durations (D2 12 part 8).
    Recent wins are stripped here so the coach package never receives them (JP 16 Dec)."""
    data = dict(dataprofile.as_of(athlete_id, day))
    data.pop("wins", None)
    records = data.get("records") or {}
    data["records"] = {
        window: {str(s): table.get(str(s)) for s in KEY_RECORD_SECONDS} for window, table in records.items()
    }
    data["record_scopes"] = RECORD_NAMES
    return data


def ride(bundle: dict, full: bool) -> dict:
    """The stored bundle as the coach reads it; a short note leaves out the timeline (D3 7.2)."""
    out = {k: v for k, v in bundle.items() if k not in ("error",)}
    if out.get("cycling"):
        out["cycling"] = {k: v for k, v in out["cycling"].items() if k not in DROPPED}
    if not full:
        out.pop("sections", None)
    return out


def summary(athlete_id: int, item: dict) -> dict:
    """One earlier activity in a line of figures (v1 coach_package._compact_summary)."""
    found = analysis.bundle(athlete_id, item["id"])
    b = found[0] if found else {}
    cyc, hr, given = b.get("cycling") or {}, b.get("hr") or {}, activities.get_input(athlete_id, item["id"])
    execution = b.get("execution") or {}
    return {
        "activity_id": item["id"], "date": item["local_date"], "name": item.get("name"),
        "set_out_to_do": activities.LABEL_NAMES.get(given.get("label")), "kind_from_data": cyc.get("suggested_tag"),
        "duration_s": item.get("timer_s"), "distance_m": item.get("distance_m"), "np_w": cyc.get("np_w"),
        "intensity_factor": cyc.get("intensity_factor"), "tss": cyc.get("tss"), "trimp": hr.get("trimp"),
        "avg_hr_bpm": (b.get("session") or {}).get("avg_heart_rate_bpm"), "efficiency_factor":
        cyc.get("efficiency_factor"), "hr_drift_pct": cyc.get("hr_drift_pct"), "execution_score_pct":
        execution.get("score_pct"), "rpe": given.get("rpe"), "feel": activities.feel_name(given.get("feel")),
    }  # fmt: skip


def _earlier(athlete_id: int, item: dict) -> list[dict]:
    return [a for a in activities.list(athlete_id, end=item["local_date"])
            if a["id"] != item["id"] and a["start_utc"] < item["start_utc"]]  # fmt: skip


def comparable(athlete_id: int, item: dict) -> list[dict]:
    """The last activities of the same sport (rides: same indoor or outdoor and the same kind by the data; v1
    _comparable read the label, JP 11 Dec)."""
    out = []
    kind = analysis.kind(athlete_id, item["id"])
    for a in _earlier(athlete_id, item):
        if a["sport"] != item["sport"]:
            continue
        cycling = item["sport"] == "cycling"
        if cycling and (a.get("indoor") != item.get("indoor") or analysis.kind(athlete_id, a["id"]) != kind):
            continue
        out.append(summary(athlete_id, a))
        if len(out) == RECENT_ACTIVITIES:
            break
    return out


def same_workout(athlete_id: int, item: dict) -> list[dict]:
    name = item.get("workout_name")
    if not name:
        return []
    found = [a for a in _earlier(athlete_id, item) if a.get("workout_name") == name]
    return [summary(athlete_id, a) for a in found[:SAME_WORKOUT_LIMIT]]


def latest(athlete_id: int, day: date, count: int = 10) -> list[dict]:
    """The athlete's last activities up to a day, for Coach chat."""
    return [summary(athlete_id, a) for a in activities.list(athlete_id, end=day.isoformat())[:count]]


LAP_DROPPED = ("fit_s", "utc", "timestamp_utc", "lap_trigger")  # file bookkeeping, not figures


def laps(item: dict) -> list[dict]:
    """The recorded laps as Garmin stored them (measured figures only, no estimates are kept by activities)."""
    parts = item.get("parts") or []
    found = (parts[0].get("laps_json") or []) if parts else []
    return [{k: v for k, v in lap.items() if k not in LAP_DROPPED} for lap in found]
