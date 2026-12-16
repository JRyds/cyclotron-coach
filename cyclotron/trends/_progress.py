"""Series for Home's figures and their history pages (v1 progress.py): power curve, durability, EF, and the
direction a figure moved over about four weeks."""

from datetime import date, timedelta
from types import SimpleNamespace

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.science import api as science
from cyclotron.trends import _aerobic, _breaks, _days, _history, _store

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
    """Best 5 and 20 minutes after 10 kJ/kg on each ride (every ride counts, JP 11 Dec)."""
    out = []
    for item in sorted(activities.list(athlete_id, start.isoformat(), end.isoformat()), key=lambda a: a["start_utc"]):
        for b in analysis.bundle(athlete_id, item["id"]):
            rows = [d for d in (b.get("cycling") or {}).get("durability", [])
                    if str(d["after_kj_per_kg"]) == DURABILITY_STEP]  # fmt: skip
            found = {d["duration_s"]: d["watts"] for d in rows}
            if found.get(1200) or found.get(300):
                out.append({"date": item["local_date"], "min20": found.get(1200), "min5": found.get(300)})
    return out


def vo2max_series(athlete_id: int, until: date) -> list[dict]:
    """Cycling VO2 max estimate over time, from each ride's stored best 5 minutes and weight (science.vo2max_series)."""
    shown = {a["id"] for a in activities.list(athlete_id, end=until.isoformat())}  # hidden activities stay out
    rows = [r for r in analysis.best_efforts(athlete_id, 300, date(1970, 1, 1), until) if r["activity_id"] in shown]
    points = [SimpleNamespace(day=date.fromisoformat(r["local_date"]),
                              extras={"best_efforts": {"300": r["watts"]}, "weight_used_kg": r["weight_kg"]})
              for r in rows if r["weight_kg"]]  # fmt: skip
    return [row for row in science.vo2max_series(points, until) if row["value"] is not None]


def best_effort_series(athlete_id: int, seconds: int, start: date | None, end: date) -> list[dict]:
    """Per-ride best power for `seconds` (max watts per day), hidden rides excluded."""
    shown = {a["id"] for a in activities.list(athlete_id, start.isoformat() if start else None, end.isoformat())}
    rows = [
        r
        for r in analysis.best_efforts(athlete_id, seconds, start or date(1970, 1, 1), end)
        if r["activity_id"] in shown
    ]
    by_day: dict[str, int] = {}
    for r in rows:
        d = r["local_date"]
        if r["watts"] and (d not in by_day or r["watts"] > by_day[d]):
            by_day[d] = r["watts"]
    return [{"date": d, "watts": by_day[d]} for d in sorted(by_day)]


def watts_at_z2_summary(athlete_id: int, day: date) -> dict:
    """Watts at the middle of Z2 (or overridden set HR) and its watts-only % change against baseline.
    No percentage before the baseline exists (6 complete weeks and 5 rides, _aerobic.baseline)."""
    settings = athletes.settings_on(athlete_id, day)
    override = settings.get("set_hr")
    max_hr = athletes.values_on(athlete_id, day).get("max_hr")
    set_hr = _aerobic.set_hr_on(override, max_hr["value"] if max_hr else None)
    h = _history.load(athlete_id)
    rows = _store.existing(athlete_id, end=day)
    whr = (rows.get(day) or {}).get("watts_at_set_hr") if day in rows else _aerobic.whr_on(h, day, set_hr)
    start = _aerobic.baseline_start(h, _breaks.all_breaks(athlete_id), day)
    base = None
    if start is not None and set_hr:
        whr_since = max(start, _days._set_hr_since(rows, day, set_hr))
        base = _aerobic.baseline(h, start, day, set_hr, whr_since)
    pct = round((whr / base.whr - 1) * 100, 1) if (base and base.whr and whr) else None
    return {
        "set_hr": set_hr,
        "overridden": bool(override),
        "watts": whr if set_hr else None,
        "baseline_watts": base.whr if base else None,
        "change_pct": pct,
    }
