"""Morning readings and markers (v1 trends.py; D2 section 9): each reading's 7-day average against the athlete's
own range, the 20th to 80th percentile of the 28 days before that week. A marker is on when the average is
outside the range on the same side 3 days running. Blank until there are enough readings, never estimated."""

from datetime import date, timedelta
from statistics import median

from cyclotron.science import api as science
from cyclotron.trends._history import History

RECOVERY_DAYS = 28  # the athlete's own range: the 4 weeks before the week
RECOVERY_WEEK_DAYS = 7
RECOVERY_MIN_WEEK = 5  # readings needed for the 7-day average
RECOVERY_MIN_RANGE = 20  # readings needed for the 4-week range
RECOVERY_RUN = 3  # days running outside the range
SLEEP_MIN_WEEK = 5
SLEEP_MIN_RANGE = 20
WEIGHT_MIN_WEEK = 3  # D0128
WEIGHT_MIN_RANGE = 8
WEIGHT_MIN_CHANGE = 0.01  # the 7-day average at least 1% of the usual away from it (scale noise)
READING_MIN_WEEK = 3  # D2 section 9: today's readings beside their own 7-day average, needing 3 readings
# Which side of the range is the marker's: HRV and sleep low; resting HR, and v2's overnight HR, breathing rate and
# steps (D2 section 9, "each against the athlete's own usual range on the same method") high.
LOW_SIDE = {"hrv": True, "rhr": False, "sleep": True, "overnight_hr": False, "breathing": False, "steps": False}


def series(h: History, key: str) -> dict[date, float]:
    if key == "weight":
        return h.weight
    return {d: v for d, r in h.health.items() if (v := r.get(key)) is not None}


def week_and_range(values: dict[date, float], day: date, min_week: int, min_range: int):
    week = [v for n in range(RECOVERY_WEEK_DAYS) if (v := values.get(day - timedelta(days=n))) is not None]
    before = [v for n in range(RECOVERY_WEEK_DAYS, RECOVERY_WEEK_DAYS + RECOVERY_DAYS)
              if (v := values.get(day - timedelta(days=n))) is not None]  # fmt: skip
    if len(week) < min_week or len(before) < min_range:
        return None
    return sum(week) / len(week), sorted(before)


def _minimums(key: str) -> tuple[int, int]:
    return (SLEEP_MIN_WEEK, SLEEP_MIN_RANGE) if key == "sleep" else (RECOVERY_MIN_WEEK, RECOVERY_MIN_RANGE)


def outside(values: dict[date, float], key: str, day: date) -> bool | None:
    found = week_and_range(values, day, *_minimums(key))
    if found is None:
        return None
    average, before = found
    if LOW_SIDE[key]:
        return average < science.percentile(before, 0.2)
    return average > science.percentile(before, 0.8)


def marker(values: dict[date, float], key: str, day: date) -> dict:
    """{average_7d, usual, on}: on is 1 outside the range 3 days running, 0 not, None when the day can't be judged."""
    found = week_and_range(values, day, *_minimums(key))
    if found is None:
        return {"average_7d": None, "usual": None, "on": None}
    average, before = found
    run = [outside(values, key, day - timedelta(days=n)) for n in range(RECOVERY_RUN)]
    return {"average_7d": round(average, 1), "usual": round(median(before), 1), "on": int(all(run))}


def _weight_side(values: dict[date, float], day: date) -> str | None:
    found = week_and_range(values, day, WEIGHT_MIN_WEEK, WEIGHT_MIN_RANGE)
    if found is None:
        return None
    average, before = found
    usual = median(before)
    far = abs(average - usual) >= WEIGHT_MIN_CHANGE * usual
    if far and average < science.percentile(before, 0.2):
        return "down"
    if far and average > science.percentile(before, 0.8):
        return "up"
    return "none"


def weight_marker(h: History, day: date) -> dict:
    found = week_and_range(h.weight, day, WEIGHT_MIN_WEEK, WEIGHT_MIN_RANGE)
    if found is None:
        return {"average_7d": None, "usual": None, "change": None}
    average, before = found
    run = [_weight_side(h.weight, day - timedelta(days=n)) for n in range(RECOVERY_RUN)]
    change = run[0] if run[0] in ("down", "up") and all(x == run[0] for x in run) else "none"
    return {"average_7d": round(average, 2), "usual": round(median(before), 2), "change": change}


def average_7d(values: dict[date, float], day: date) -> float | None:
    """The plain 7-day average beside today's reading, needing 3 readings (D2 section 9)."""
    week = [v for n in range(RECOVERY_WEEK_DAYS) if (v := values.get(day - timedelta(days=n))) is not None]
    return round(sum(week) / len(week), 1) if len(week) >= READING_MIN_WEEK else None


def morning(h: History, day: date) -> dict:
    """{readings, averages, markers} for one day."""
    out: dict = {"readings": {k: h.health.get(day, {}).get(k) for k in LOW_SIDE}, "averages": {}, "markers": {}}
    out["readings"]["weight"] = h.weight.get(day)
    for key in LOW_SIDE:
        values = series(h, key)
        out["averages"][key] = average_7d(values, day)
        out["markers"][key] = marker(values, key, day)
    out["markers"]["weight"] = weight_marker(h, day)
    return out
