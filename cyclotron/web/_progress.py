"""Progress page (/progress): goals, 4-week consistency & YTD, Recent wins, Power records, and What your rides show.

Display only: every figure comes from athletes, activities, trends, dataprofile, and calendar through their api.py.
"""

import math
from datetime import date, datetime

from fastapi import APIRouter, Depends, Request

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import api as coach
from cyclotron.dataprofile import api as dataprofile
from cyclotron.science import api as science
from cyclotron.trends import api as trends
from cyclotron.web import _home, _roadmap_view
from cyclotron.web._common import need_user, render, verify_csrf
from cyclotron.web._rider import duration

router = APIRouter(dependencies=[Depends(verify_csrf)])

WINS_VISIBLE = 8  # layout choice with no source (draft §15); older rows sit in <details>
MEASURE_ICONS = {
    "ftp": "power",
    "watts_at_z2": "aero",
    "best_5min": "power",
    "best_20min": "power",
    "weight": "weight",
}
CURVE_X_TICKS = [(5, "5 s"), (30, "30 s"), (180, "3 min"), (720, "12 min"), (3600, "1 h"), (14400, "4 h")]


def _hm(seconds: float) -> str:
    total_m = round(seconds / 60)
    h, m = divmod(total_m, 60)
    return f"{h} h {m} min" if h else f"{m} min"


def _countdown(target_day: date, today: date) -> tuple[str, str]:
    days = (target_day - today).days
    if days < 0:
        return "Past", ""
    if days == 0:
        return "Today", ""
    if days >= 14:
        weeks = round(days / 7)
        return str(weeks), f"week{'s' if weeks != 1 else ''} away"
    return str(days), f"day{'s' if days != 1 else ''} away"


def _goal_cards(athlete_id: int, today: date, dp: dict | None, trend_day: dict | None) -> list[dict]:
    sections = (athletes.coach_profile(athlete_id) or {}).get("sections") or {}
    raw_goals = (sections.get("goals_v2") or {}).get("goals") or (sections.get("goals") or {}).get("goals") or []
    values = athletes.values_on(athlete_id, today)
    records_all = ((dp or {}).get("records") or {}).get("all") or {}
    z2 = trends.watts_at_z2_summary(athlete_id, today)
    eftp = (trend_day or {}).get("estimated_ftp")
    cards = []
    for g in raw_goals:
        kind = g.get("kind") or g.get("type") or "general"
        measure = g.get("measure")
        by_str = g.get("by")
        by_date = date.fromisoformat(by_str) if by_str else None
        text = g.get("event_name") or g.get("text") or ""
        target_text = g.get("target") or ""
        tv = g.get("target_value")

        if kind == "metric" and measure and measure != "other":
            unit = athletes.MEASURE_UNITS.get(measure, "")
            places = 1 if measure == "weight" else 0
            cur = None
            extra_note = ""
            if measure == "ftp":
                cur = (values.get("ftp") or {}).get("value")
                if eftp and eftp.get("value"):
                    extra_note = f"Estimated FTP from rides: {eftp['value']} W"
            elif measure == "watts_at_z2":
                cur = z2["watts"]
                if z2["set_hr"]:
                    extra_note = f"at {z2['set_hr']} bpm"
                if z2["change_pct"] is not None:
                    sign = "+" if z2["change_pct"] > 0 else ""
                    pct_txt = f"{sign}{z2['change_pct']:.1f}% watts vs baseline"
                    extra_note = f"{extra_note} · {pct_txt}" if extra_note else pct_txt
            elif measure == "best_5min":
                cur = (records_all.get("300") or {}).get("watts")
            elif measure == "best_20min":
                cur = (records_all.get("1200") or {}).get("watts")
            elif measure == "weight":
                cur = (values.get("weight") or {}).get("value")

            status = ""
            if cur is not None and tv is not None:
                if measure == "weight":
                    diff = round(cur - tv, 1)
                    if abs(diff) < 0.05:
                        status = "Reached"
                    elif diff > 0:
                        status = f"{diff:.1f} kg above target"
                    else:
                        status = f"{abs(diff):.1f} kg below target"
                else:
                    if cur >= tv:
                        status = "Reached"
                    else:
                        status = f"{round(tv - cur)} {unit} to go"

            shown_target = target_text or (f"{tv:g} {unit}".strip() if tv is not None else "")
            cards.append(
                {
                    "kind": "metric",
                    "clickable": True,
                    "pop": True,
                    "href": f"/history/{measure}",
                    "icon": MEASURE_ICONS.get(measure, "power"),
                    "title": athletes.MEASURES.get(measure, measure),
                    "value": cur,
                    "unit": unit,
                    "places": places,
                    "target": shown_target,
                    "by": by_str,
                    "status": status,
                    "note": extra_note,
                    "text": text,
                }
            )
        elif kind == "event":
            big, big_unit = _countdown(by_date, today) if by_date else ("", "")
            cards.append(
                {
                    "kind": "event",
                    "clickable": bool(by_date),
                    "pop": False,
                    "href": f"/calendar?view=month&date={by_str}" if by_date else "",
                    "icon": "load",
                    "title": target_text or text or "Event",
                    "value_text": big,
                    "unit": big_unit,
                    "by": by_str,
                    "text": text if target_text and text != target_text else "",
                }
            )
        else:
            cards.append(
                {
                    "kind": "general",
                    "clickable": False,
                    "pop": False,
                    "href": "",
                    "icon": "load",
                    "title": target_text or "Goal",
                    "by": by_str,
                    "text": text or target_text,
                }
            )
    return cards


def _ytd(athlete_id: int, today: date, history_starts: str | None) -> dict:
    jan1 = f"{today.year}-01-01"
    items = activities.list(athlete_id, start=jan1, end=today.isoformat())
    cycling = [a for a in items if a.get("sport") == "cycling"]
    cyc_dist_km = round(sum(float(a.get("distance_m") or 0) for a in cycling) / 1000, 1)
    cyc_s = sum(float(a.get("timer_s") or 0) for a in cycling)
    cyc_ascent = round(sum(float(a.get("ascent_m") or 0) for a in cycling))

    by_sport: dict[str, float] = {}
    for a in items:
        sport = (a.get("sport") or "other").replace("_", " ").capitalize()
        by_sport[sport] = by_sport.get(sport, 0.0) + float(a.get("timer_s") or 0)
    total_s = sum(by_sport.values())
    sport_parts = [f"{s} {round(sec / 3600)} h" for s, sec in sorted(by_sport.items(), key=lambda x: -x[1]) if sec > 0]
    since = history_starts if (history_starts and history_starts > jan1) else None
    return {
        "year": today.year,
        "since": since,
        "cyc_km": cyc_dist_km,
        "cyc_time": _hm(cyc_s),
        "cyc_ascent": cyc_ascent,
        "cyc_rides": len(cycling),
        "all_time": _hm(total_s),
        "all_count": len(items),
        "sport_line": " · ".join(sport_parts[:4]),
    }


def _power_curve_svg(dp: dict | None) -> dict | None:
    if not dp or not dp.get("records"):
        return None
    recs = dp["records"]
    durs = science.BEST_EFFORT_SECONDS
    max_w = max(
        ((recs.get(w) or {}).get(str(s), {}) or {}).get("watts") or 0 for w in ("all", "90d", "6w") for s in durs
    )
    if max_w <= 0:
        return None
    y_max = math.ceil(max_w / 100) * 100
    lo, hi = math.log(durs[0]), math.log(durs[-1])

    def px(sec: int) -> float:
        return round(600 * (math.log(sec) - lo) / (hi - lo), 1)

    def py(w: int) -> float:
        return round(210 - (w / y_max) * 200, 1)

    paths = {}
    for w in ("all", "90d", "6w"):
        pts = [(px(s), py(r["watts"])) for s in durs if (r := (recs.get(w) or {}).get(str(s))) and r.get("watts")]
        paths[w] = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(pts))
    ys = [str(round(y_max * k / 4)) for k in range(4, -1, -1)]
    grid = " ".join(f"M0,{round(10 + i * 50)}H600" for i in range(5))
    return {"paths": paths, "ys": ys, "xs": [lbl for _, lbl in CURVE_X_TICKS], "grid": grid}


@router.get("/progress")
def progress_page(request: Request):
    me = need_user(request)
    aid = me["id"]
    today = datetime.now(athletes.zone(aid)).date()
    dp = dataprofile.get(aid, today) or dataprofile.refresh(aid)
    trend_day = trends.day(aid, today)
    cons = calendar.consistency(aid, today)
    if not cons["has_plan"]:
        cons["time_text"] = _hm(cons["seconds"])
    wins = (dp or {}).get("wins") or []
    return render(
        request,
        "progress.html",
        me=me,
        dp=dp,
        dur=duration,
        goals=_goal_cards(aid, today, dp, trend_day),
        cons=cons,
        ytd=_ytd(aid, today, (dp or {}).get("history_starts")),
        wins_top=wins[:WINS_VISIBLE],
        wins_older=wins[WINS_VISIBLE:],
        curve=_power_curve_svg(dp),
        phase=_home.phase_view(aid, today),
        roadmap_grid=_roadmap_view.build_grid(coach.active_roadmap(aid), today),
    )
