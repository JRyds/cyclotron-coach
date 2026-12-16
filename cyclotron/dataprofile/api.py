"""dataprofile: the athlete data profile (D2 section 13, nine parts), stored per day and read as of an activity's
day. Every function takes athlete_id first."""

import json
from datetime import date, datetime

from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.dataprofile import _more, _parts, _rides, _wins
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends

__all__ = ["as_of", "build", "get", "lr_balance", "refresh"]

lr_balance = _rides.lr_balance  # Garmin's left/right pedal balance field as {"left", "right"} percentages


def build(athlete_id: int, day: date) -> dict:
    """The whole profile as it stood on a day: every part from rides up to it."""
    rides = _rides.rides(athlete_id, day)
    best = _parts.records(rides, day)
    trend_day = trends.day(athlete_id, day)
    durability = trends.durability_series(athlete_id, date.min, day)
    values = athletes.values_on(athlete_id, day)
    return {
        "built": day.isoformat(),
        "history_starts": rides[0]["day"].isoformat() if rides else None,
        "athlete": {k: (values.get(k) or {}).get("value") for k in ("weight", "max_hr")},
        "records": best,
        "coverage": _parts.coverage(rides, best),
        "typical": _parts.typical(rides, day, analysis.KIND_NAMES),
        "aerobic": _parts.aerobic(rides, day, trend_day, durability),
        "capacity": _more.capacity(athlete_id, rides, day),
        "load": _more.load(rides, day, trend_day),
        "recovery": _more.recovery(athlete_id, day),
        "technique": _more.technique(rides, _rides.lr_balance),
        "wins": _wins.recent_wins(rides, day),
    }


def refresh(athlete_id: int, day: date | None = None) -> dict | None:
    """Build and store the profile for a day (today by default). Logs and returns None if it fails, so a sync
    never stops (v1)."""
    day = day or datetime.now(athletes.zone(athlete_id)).date()
    try:
        data = build(athlete_id, day)
    except Exception as exc:  # the profile must never stop a sync
        platform.log(athlete_id, "processing", "warning", f"Data profile not updated: {type(exc).__name__}: {exc}",
                     "dataprofile")  # fmt: skip
        return None
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO dataprofile_days VALUES (?, ?, ?, ?) ON CONFLICT (athlete_id, date) DO UPDATE SET "
            "profile_json = excluded.profile_json, computed_utc = excluded.computed_utc",
            (athlete_id, day.isoformat(), json.dumps(data), platform.utc_now()),
        )
    return data


def get(athlete_id: int, day: date) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute("SELECT profile_json FROM dataprofile_days WHERE athlete_id = ? AND date = ?",
                           (athlete_id, day.isoformat())).fetchone()  # fmt: skip
    return json.loads(row["profile_json"]) if row else None


def as_of(athlete_id: int, day: date) -> dict:
    """The profile as it stood on an activity's day, so a later ride never leaks into an earlier note: the stored
    one for that day, else built and stored now from rides up to it."""
    return get(athlete_id, day) or refresh(athlete_id, day) or build(athlete_id, day)
