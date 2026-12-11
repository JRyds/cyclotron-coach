"""Daily figures per athlete (v1 trends.py; D2 sections 4, 9, 10, 16). Worked out from stored figures; the coach
reads them and never calculates.

Per day: TRIMP and session RPE; 7-day load and usual load (average week of the 6 weeks before, blank until the
history reaches back that far); fitness, fatigue and form on daily TRIMP (42/7, Part B 15), "settling" while the
history is shorter than one fitness time constant (42 days, a Choice: D2 open point 2 gives no figure); morning
readings and markers; set HR, watts at set HR, EF of the last 6 Endurance rides, the fitness line and its colour;
estimated FTP (95% of the best 20 minutes in 6 weeks, labelled "from rides", Part B 12); intensity band seconds
over 7 days, 4 and 6 weeks."""

from datetime import date, timedelta

from cyclotron.science import api as science
from cyclotron.trends import _aerobic, _markers
from cyclotron.trends._history import History

LOAD_DAYS = 7
USUAL_WEEKS = 6
BAND_WINDOWS = (7, 28, 42)
EFTP_WINDOW_DAYS = 42
EFTP_FACTOR = science.TWENTY_MIN_FACTOR
SETTLING_DAYS = 42


def loads(h: History, day: date) -> tuple[float, float | None]:
    week = sum(h.load_by_day.get(day - timedelta(days=n), 0.0) for n in range(LOAD_DAYS))
    usual = None
    if h.first_day is not None and h.first_day <= day - timedelta(days=LOAD_DAYS + USUAL_WEEKS * 7 - 1):
        span = range(LOAD_DAYS, LOAD_DAYS + USUAL_WEEKS * 7)
        usual = sum(h.load_by_day.get(day - timedelta(days=n), 0.0) for n in span) / USUAL_WEEKS
    return round(week, 1), (round(usual, 1) if usual is not None else None)


def band_seconds(h: History, day: date, days: int) -> dict:
    start = day - timedelta(days=days - 1)
    rows = [b for b in h.bands if start <= b[0] <= day]
    return {k: round(sum(b[i] for b in rows), 1) for i, k in ((1, "low"), (2, "high"), (3, "above"))}


def estimated_ftp(h: History, day: date) -> dict | None:
    window = [(w, d) for d, w in h.best_20min if day - timedelta(days=EFTP_WINDOW_DAYS - 1) <= d <= day]
    if not window:
        return None
    watts, effort_day = max(window)
    return {"value": science.whole(watts * EFTP_FACTOR), "from": effort_day.isoformat()}


def fitness_model(h: History, last: date) -> dict[date, dict]:
    """Fitness, fatigue and form for every day from the first activity, from 0 (D2 open point 2)."""
    if h.first_day is None:
        return {}
    days = [h.first_day + timedelta(days=n) for n in range((last - h.first_day).days + 1)]
    found = science.fitness_fatigue_form([(d, h.load_by_day.get(d, 0.0)) for d in days])
    return {f["day"]: f for f in found}


def figures(h: History, breaks: list[dict], day: date, set_hr: int | None, rows: dict, model: dict) -> dict:
    """Every trend figure for one day, as stored."""
    load_7d, usual = loads(h, day)
    whr = _aerobic.whr_on(h, day, set_hr)
    ef = _aerobic.ef_on(h, day)
    start = _aerobic.baseline_start(h, breaks, day)
    base = None
    if start is not None:
        base = _aerobic.baseline(h, start, day, set_hr, max(start, _set_hr_since(rows, day, set_hr)))
    pct = _aerobic.fitness_pct(base, ef, whr)
    before = rows.get(day - timedelta(days=_aerobic.COLOUR_LOOKBACK_DAYS), {}).get("fitness_line")
    morning = _markers.morning(h, day)
    f = model.get(day, {})
    return {
        "trimp": round(h.load_by_day[day], 1) if day in h.load_by_day else None,
        "session_rpe": round(h.session_rpe_by_day[day]) if day in h.session_rpe_by_day else None,
        "load_7d": load_7d, "usual_load": usual,
        "fitness": f.get("fitness"), "fatigue": f.get("fatigue"), "form": f.get("form"),
        "settling": int(h.first_day is None or (day - h.first_day).days < SETTLING_DAYS),
        "resting_hr_7d": morning["averages"]["rhr"], "hrv_7d": morning["averages"]["hrv"],
        "sleep_7d": morning["averages"]["sleep"], "overnight_hr_7d": morning["averages"]["overnight_hr"],
        "breathing_7d": morning["averages"]["breathing"], "steps_7d": morning["averages"]["steps"],
        "readings": morning["readings"], "markers": morning["markers"],
        "set_hr": set_hr, "watts_at_set_hr": whr if set_hr else None, "ef_6": ef, "fitness_line": pct,
        "fitness_colour": _aerobic.colour(h, day, pct, before, base), "estimated_ftp": estimated_ftp(h, day),
        "intensity": {str(n): band_seconds(h, day, n) for n in BAND_WINDOWS},
    }  # fmt: skip


def _set_hr_since(rows: dict, day: date, set_hr: int | None) -> date:
    """The first day of the unbroken run of days, up to this one, with this set HR (the watts part restarts)."""
    since, back = day, day - timedelta(days=1)
    while back in rows and rows[back].get("set_hr") == set_hr:
        since, back = back, back - timedelta(days=1)
    return since
