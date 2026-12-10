"""Series for Home's figures and their history pages (v1 progress.py): power curve, durability, EF, and the
direction a figure moved over about four weeks."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.science import api as science

TREND_LOOKBACK_DAYS = 28
CURVE_WINDOWS = (30, 90, 365)
DURABILITY_STEP = "10"  # kJ/kg: the first step, which most long rides reach
DIRECTION_TOLERANCE = 0.02  # v1 progress.direction's default


def direction(now, before, tolerance: float = DIRECTION_TOLERANCE) -> str:
    """'up', 'down' or 'flat', comparing with the value about four weeks earlier."""
    if now is None or before is None or before == 0:
        return "flat"
    change = (now - before) / abs(before)
    if change > tolerance:
        return "up"
    if change < -tolerance:
        return "down"
    return "flat"


def power_curve(athlete_id: int, until: date) -> dict[int, dict[int, dict]]:
    """Best power per duration over each window: {window: {duration_s: {watts, date}}}."""
    out: dict[int, dict[int, dict]] = {}
    for window in CURVE_WINDOWS:
        start = until - timedelta(days=window - 1)
        best = {}
        for seconds in science.BEST_EFFORT_SECONDS:
            found = analysis.best_efforts(athlete_id, seconds, start, until)
            if found:
                best[seconds] = {"watts": found[0]["watts"], "date": found[0]["local_date"]}
        out[window] = best
    return out


def durability_series(athlete_id: int, start: date, end: date) -> list[dict]:
    """Best 5 and 20 minutes after 10 kJ/kg on each ride that counts (off days and open checks left out)."""
    out = []
    for item in sorted(activities.list(athlete_id, start.isoformat(), end.isoformat()), key=lambda a: a["start_utc"]):
        if not analysis.tag_check(athlete_id, item["id"])["counts"]:
            continue
        for b in analysis.bundle(athlete_id, item["id"]):
            rows = [d for d in (b.get("cycling") or {}).get("durability", [])
                    if str(d["after_kj_per_kg"]) == DURABILITY_STEP]  # fmt: skip
            found = {d["duration_s"]: d["watts"] for d in rows}
            if found.get(1200) or found.get(300):
                out.append({"date": item["local_date"], "min20": found.get(1200), "min5": found.get(300)})
    return out
