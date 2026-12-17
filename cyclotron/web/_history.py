"""Figure history (D4): tap a figure on Home for a line over time with a range switch, the value now, one sentence
on how it is worked out, and the dated points. Values set by a test, the athlete or an accepted suggestion show
as steps. Displays only: the figures come from athletes, trends and health as they stored them."""

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from cyclotron.athletes import api as athletes
from cyclotron.health import api as health
from cyclotron.trends import api as trends
from cyclotron.web import _chart
from cyclotron.web._common import need_user, render, verify_csrf
from cyclotron.web._history_guides import guide_for

router = APIRouter(dependencies=[Depends(verify_csrf)])
RANGES = {"6w": ("6 weeks", 42), "3m": ("3 months", 91), "1y": ("1 year", 365), "all": ("All", None)}
POINTS_LISTED = 30  # newest dated points under the line


def _values(kind: str):
    return lambda a, start: [(date.fromisoformat(e["valid_from"]), e["value"]) for e in athletes.history(a, kind)]


def _daily(column: str, scale: float = 1):
    return lambda a, start: [
        (date.fromisoformat(r["date"]) if isinstance(r["date"], str) else r["date"],
         round(r[column] / scale, 2) if scale != 1 else r[column])
        for r in trends.series(a, start) if r.get(column) is not None
    ]  # fmt: skip


def _estimated(a: int, start):
    return [(date.fromisoformat(r["date"]) if isinstance(r["date"], str) else r["date"], r["estimated_ftp"]["value"])
            for r in trends.series(a, start) if r.get("estimated_ftp")]  # fmt: skip


def _durability(a: int, start):
    return [(date.fromisoformat(r["date"]), r["min20"]) for r in trends.durability_series(a, start or date.min,
            date.today()) if r.get("min20")]  # fmt: skip


def _vo2max(a: int, start):
    today = datetime.now(athletes.zone(a)).date()
    return [(date.fromisoformat(r["date"]), r["value"]) for r in trends.vo2max_series(a, today)]


def _best_effort(seconds: int):
    def read(a: int, start):
        today = datetime.now(athletes.zone(a)).date()
        return [
            (date.fromisoformat(r["date"]), r["watts"]) for r in trends.best_effort_series(a, seconds, start, today)
        ]

    return read


def _goal_target(athlete_id: int, key: str, unit: str, places: int) -> tuple[str, float] | None:
    """First figure goal matching `key` that has a numeric target_value, for the dotted .ln-goal line."""
    sections = (athletes.coach_profile(athlete_id) or {}).get("sections") or {}
    goals = (sections.get("goals_v2") or {}).get("goals") or (sections.get("goals") or {}).get("goals") or []
    for g in goals:
        if (
            (g.get("kind") or g.get("type")) == "metric"
            and g.get("measure") == key
            and g.get("target_value") is not None
        ):
            tv = g["target_value"]
            return f"Goal target ({_chart.value_text(tv, unit, places)})", float(tv)
    return None


def _morning(column: str, scale: float):
    def read(a: int, start):
        today = datetime.now(athletes.zone(a)).date()
        rows = health.days(a, start or today - timedelta(days=3650), today)
        return [(date.fromisoformat(r["date"]) if isinstance(r["date"], str) else r["date"],
                 round(r[column]) if scale == 1 else round(r[column] / scale, 1))
                for r in rows if r.get(column) is not None]  # fmt: skip

    return read


# key: (name, unit, steps, read, how it is worked out). The sentences say what the modules do (D2, D3).
FIGURES = {
    "ftp": ("FTP", "W", True, _values("ftp"), "Set by you at setup or in Settings. Garmin's estimate is never used. Each change shows as a step."),
    "estimated_ftp": ("Estimated FTP from rides", "W", False, _estimated, "95% of your best 20 minutes in the 42 days "
                      "up to each day. Shown beside your FTP; it never replaces it."),
    "cp": ("Critical power", "W", True, _values("cp"), "Your saved Critical Power values, each change shown as a step."),
    "max_hr": ("Max HR", "bpm", True, _values("max_hr"), "Set by you at setup or in Settings. Your heart rate zones "
               "follow it. Each change shows as a step."),
    "weight": ("Weight", "kg", False, _values("weight"), "Your Garmin weigh-ins, and any weight you entered at setup."),
    "fitness": ("Fitness, fatigue, form", "", False, _daily("fitness"), "Fitness (42-day weighted average of daily TRIMP), fatigue (7-day weighted "
                "average), and form (yesterday's fitness minus fatigue), from your first activity."),
    "fatigue": ("Fatigue", "", False, _daily("fatigue"), "A 7-day weighted average of your daily TRIMP."),
    "form": ("Form", "", False, _daily("form"), "Yesterday's fitness minus yesterday's fatigue."),
    "load_7d": ("7-day load", "", False, _daily("load_7d"), "The load of the last 7 days, against your usual week "
                "(the 6 weeks before)."),
    "fitness_line": ("Fitness line", "%", False, _daily("fitness_line"), "Watts at your set heart rate against your "
                     "baseline, from rides the data shows were steady. Needs 5 such rides."),
    "ef": ("Efficiency factor", "", False, _daily("ef_6"), "Normalised Power divided by average heart rate, the "
           "median of your last 6 steady rides."),
    "durability": ("Durability", "W", False, _durability, "Your best 20 minutes after 10 kJ/kg of work, on each long "
                   "ride with power."),
    "vo2max": ("Cycling VO2 max", "ml/kg/min", False, _vo2max, "Estimated from your best 5-minute power per kg in the "
               "last 6 weeks (Sitko et al. 2021). Garmin's estimate is never used."),
    "resting_hr": ("Resting HR", "bpm", False, _morning("resting_hr", 1), "Garmin's resting heart rate for each day. "
                   "A missing day is missing, never estimated."),
    "hrv": ("HRV overnight", "ms", False, _morning("hrv_overnight_ms", 1), "Garmin's overnight HRV average for each "
            "night."),
    "sleep": ("Sleep", "h", False, _morning("sleep_s", 3600), "Garmin's sleep time for each night."),
    "breathing": ("Breathing rate", "brpm", False, _morning("breathing_brpm", 1), "Garmin's overnight breathing rate "
                  "for each night."),
    "watts_at_z2": ("Watts at the middle of Z2", "W", False, _daily("watts_at_set_hr"), ""),
    "best_5min": ("Best 5-minute power", "W", False, _best_effort(300), ""),
    "best_20min": ("Best 20-minute power", "W", False, _best_effort(1200), ""),
}  # fmt: skip


RELATED = {
    "ftp": ("estimated_ftp", "cp"),
    "estimated_ftp": ("ftp",),
    "cp": ("ftp",),
    "fitness": ("load_7d",),
    "fatigue": ("fitness", "load_7d"),
    "form": ("fitness", "load_7d"),
    "load_7d": ("fitness",),
    "fitness_line": ("ef",),
    "ef": ("fitness_line",),
}
PLACES = {"ef": 2, "ftp": 0, "estimated_ftp": 0, "cp": 0, "max_hr": 0, "durability": 0, "load_7d": 0,
          "resting_hr": 0, "hrv": 0, "breathing": 0, "watts_at_z2": 0, "best_5min": 0, "best_20min": 0}  # fmt: skip


def _rolling_7d(points: list[tuple[date, float]]) -> list[tuple[date, float]]:
    out = []
    for i, (day, _) in enumerate(points):
        win = [v for d, v in points[: i + 1] if (day - d).days < 7]
        if len(win) >= 2:
            out.append((day, round(sum(win) / len(win), 1)))
    return out


def _overlays(key: str, athlete_id: int, start: date | None, last: date, found: list[tuple[date, float]]):
    def clip(pts):
        return [p for p in sorted(pts) if p[0] <= last and (start is None or p[0] >= start)]

    if key == "fitness":
        return "Fitness", [("Fatigue", "var(--z4)", False, clip(_daily("fatigue")(athlete_id, start))),
                           ("Form", "var(--z3)", False, clip(_daily("form")(athlete_id, start)))]  # fmt: skip
    if key == "load_7d":
        return "7-day load", [("Usual load", "var(--muted)", True, clip(_daily("usual_load")(athlete_id, start)))]
    if key == "weight":
        return "Weight", [("7-day average", "var(--muted)", True, _rolling_7d(found))]
    morning_avg = {"resting_hr": ("Resting HR", "resting_hr_7d", 1), "hrv": ("HRV", "hrv_7d", 1),
                   "sleep": ("Sleep", "sleep_7d", 3600), "breathing": ("Breathing", "breathing_7d", 1)}  # fmt: skip
    if key in morning_avg:
        lbl, col, scale = morning_avg[key]
        return lbl, [("7-day average", "var(--muted)", True, clip(_daily(col, scale)(athlete_id, start)))]
    return "", []


def _end(text: str, today: date) -> date:
    try:
        return min(date.fromisoformat(text), today)
    except ValueError:
        return today


@router.get("/history/{key}")
def history(request: Request, key: str, span: str = Query("3m", alias="range"), end: str = "", part: int = 0):
    """The figure's history: as a pop-out's inside (part=1, fetched by static/popout.js), else as its own page."""
    me = need_user(request)
    if key not in FIGURES:
        raise HTTPException(status_code=404, detail="No history for that figure.")
    name, unit, steps, read, how = FIGURES[key]
    span = span if span in RANGES else "3m"
    today = datetime.now(athletes.zone(me["id"])).date()
    days = RANGES[span][1]
    last = _end(end, today) if days else today  # v1 card_parts.period: step back and forward a whole period
    start = last - timedelta(days=days - 1) if days else None
    steps_nav = {"prev": last - timedelta(days=days), "next": None if last >= today else min(last + timedelta(days=days), today),
                 "end": last if last < today else None} if days else None  # fmt: skip
    found = [p for p in sorted(read(me["id"], start)) if p[0] <= last]
    if steps and start:  # the value in force at the start of the range, then its changes
        before = [p for p in found if p[0] < start]
        found = ([(start, before[-1][1])] if before else []) + [p for p in found if p[0] >= start]
    elif start:
        found = [p for p in found if p[0] >= start]
    places = PLACES.get(key, 1)
    main_label, extra = _overlays(key, me["id"], start, last, found)
    goal = _goal_target(me["id"], key, unit, places)
    chart = _chart.build(
        found, start or (found[0][0] if found else today), last, steps, unit, places, extra, main_label or name, goal
    )
    guide = guide_for(key, how)
    z2_note = None
    if key == "watts_at_z2":
        z2 = trends.watts_at_z2_summary(me["id"], last)
        parts = []
        if z2["overridden"] and z2["set_hr"]:
            parts.append(f"Using your set heart rate ({z2['set_hr']} bpm)")
        elif z2["set_hr"]:
            parts.append(f"At {z2['set_hr']} bpm (middle of HR Z2)")
        if z2["change_pct"] is not None:
            sign = "+" if z2["change_pct"] > 0 else ""
            parts.append(f"{sign}{z2['change_pct']:.1f}% watts change vs baseline ({z2['baseline_watts']} W)")
        z2_note = " · ".join(parts) if parts else None
    return render(request, "_history_pop.html" if part else "history.html", me=me, key=key, figure_name=name, unit=unit, how=guide["how"], guide=guide, span=span, ranges=RANGES,
                  now=found[-1] if found else None, chart=chart, in_pop=bool(part), places=places, z2_note=z2_note,
                  low=min((v for _, v in found), default=None), high=max((v for _, v in found), default=None),
                  listed=list(reversed(found))[:POINTS_LISTED] if steps else [],
                  related=[(k, FIGURES[k][0]) for k in RELATED.get(key, ())], nav=steps_nav,
                  range_text=f"{start.day} {start:%b %Y} – {last.day} {last:%b %Y}" if start else RANGES[span][0])  # fmt: skip
