"""Typed daily readings from Garmin's responses (v1 health.figures, reading the fields D3 keeps).

Used: resting HR, overnight HRV, sleep hours, overnight average HR, overnight breathing rate, steps.
Stored only, never sent to the coach (D2 section 9): sleep stages, SpO2, floors, the day's highest HR.
Garmin's Sleep Score, Body Battery and stress are not read (JP, 10 Dec).
"""

import json
from datetime import UTC, date, datetime

from cyclotron.platform import api as platform

COLUMNS = ("resting_hr", "hrv_overnight_ms", "sleep_s", "sleep_start_utc", "sleep_end_utc", "overnight_hr",
           "breathing_brpm", "steps", "sleep_stages_json", "spo2_avg", "floors_up", "hr_high")  # fmt: skip


def _first(value, key: str | None = None) -> dict:
    """Garmin's daily responses come as a dict, a list of one dict, or wrapped in a key."""
    if key and isinstance(value, dict) and key in value:
        value = value[key]
    if isinstance(value, list):
        return value[0] if value and isinstance(value[0], dict) else {}
    return value if isinstance(value, dict) else {}


def _whole(value):
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _instant(millis) -> str | None:
    if millis is None:
        return None
    return datetime.fromtimestamp(millis // 1000, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def figures(kinds: dict) -> dict:
    """The day's readings from Garmin's responses by kind (sleep, hrv, summary). Missing stays None."""
    sleep = _first(kinds.get("sleep"), "dailySleepDTO")
    hrv = _first(kinds.get("hrv"))
    hrv = hrv.get("hrvSummary", hrv)
    summary = _first(kinds.get("summary"), "data")
    movement = summary.get("movement") or {}
    heart = summary.get("heartRate") or {}
    stages = {k: _whole(sleep.get(f"{k}SleepSeconds")) for k in ("deep", "light", "rem", "awake")}
    steps = (movement.get("steps") or {}).get("value", summary.get("totalSteps"))
    return {
        "resting_hr": _whole(heart.get("restingValue", summary.get("restingHeartRate"))),
        "hrv_overnight_ms": _whole(hrv.get("lastNightAvg")),
        "sleep_s": _whole(sleep.get("sleepTimeSeconds")) or None,
        "sleep_start_utc": _instant(sleep.get("sleepStartTimestampGMT")),
        "sleep_end_utc": _instant(sleep.get("sleepEndTimestampGMT")),
        "overnight_hr": None if sleep.get("avgHeartRate") is None else round(sleep["avgHeartRate"]),
        "breathing_brpm": sleep.get("averageRespirationValue"),
        "steps": _whole(steps),
        "sleep_stages_json": json.dumps(stages) if any(v is not None for v in stages.values()) else None,
        "spo2_avg": sleep.get("averageSpO2Value"),
        "floors_up": _whole((movement.get("floorsAscended") or {}).get("value")),
        "hr_high": _whole(heart.get("maxValue", summary.get("maxHeartRate"))),
    }


def save_day(athlete_id: int, day: date, kinds: dict) -> dict:
    """Merge the readings from these kinds into the day's row (a kind not given leaves its columns as they are)."""
    found = {k: v for k, v in figures(kinds).items() if v is not None}
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO health_days (athlete_id, date, updated_utc) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
            (athlete_id, day.isoformat(), platform.utc_now()),
        )
        for column, value in found.items():
            conn.execute(
                f"UPDATE health_days SET {column} = ?, updated_utc = ? WHERE athlete_id = ? AND date = ?",
                (value, platform.utc_now(), athlete_id, day.isoformat()),
            )
    return found


def days(athlete_id: int, start: date, end: date) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM health_days WHERE athlete_id = ? AND date BETWEEN ? AND ? ORDER BY date",
            (athlete_id, start.isoformat(), end.isoformat()),
        ).fetchall()
    return [dict(r) for r in rows]


def missing(athlete_id: int, start: date, end: date, column: str) -> list[date]:
    """Days in the range whose reading is still blank."""
    have = {r["date"] for r in days(athlete_id, start, end) if r.get(column) is not None}
    span = (end - start).days + 1
    return [d for i in range(span) if (d := date.fromordinal(start.toordinal() + i)).isoformat() not in have]
