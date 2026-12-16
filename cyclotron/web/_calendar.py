"""The calendar routes (Milestones 1 & 2, ported from v1 routes/calendar.py): Week and Month views, Day pop-up."""

from datetime import date, datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.health import api as health
from cyclotron.science import api as science
from cyclotron.trends import api as trends
from cyclotron.web import _calendar_plan as cp, _calendar_view as cv, _plan_card
from cyclotron.web._common import go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])

SHOW_KEY = "calendar_show"  # Filter by Category selection, kept in the browser session
WEEKLY_KEY = "calendar_weekly"  # Weekly Totals column on/off in Month view


def _anchor(value: str | None, today: date) -> date | None:
    if not value:
        return today
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _week_anchor(view: str, anchor: date, today: date) -> date:
    """Week view from Month opens on today's week when today is in the month shown, else the 1st's week."""
    if view == "week":
        return anchor
    if (anchor.year, anchor.month) == (today.year, today.month):
        return today
    return anchor.replace(day=1)


def _link(view: str, day: date, totals: str | None = None) -> str:
    params = {"view": view, "date": day.isoformat()}
    if totals:
        params["totals"] = totals
    return f"/calendar?{urlencode(params)}"


def _filter_state(request: Request, shown_sports: list[str]) -> tuple[set[str], int]:
    params = request.query_params
    if params.get("filter") == "1":
        chosen: set[str] | None = set(params.getlist("show"))
        request.session[SHOW_KEY] = sorted(chosen)
    else:
        stored = request.session.get(SHOW_KEY)
        chosen = set(stored) if isinstance(stored, list) else None
    cat_keys = [k for k, _ in cp.CATEGORIES]
    if chosen is None:
        hidden: set[str] = set()
    else:
        hidden = {c for c in cat_keys if c not in chosen}
        hidden |= {s for s in shown_sports if f"sport:{s}" not in chosen}
    ticked = len([c for c in cat_keys if c not in hidden]) + len([s for s in shown_sports if s not in hidden])
    return hidden, ticked


def render_calendar(
    request: Request,
    me: dict,
    *,
    chooser: dict | None = None,
    fallback_anchor: date | None = None,
):
    athlete_id = me["id"]
    params = request.query_params
    view = params.get("view", "month")
    today = datetime.now(athletes.zone(athlete_id)).date()
    anchor = _anchor(params.get("date"), fallback_anchor or today)
    if view not in cv.VIEWS or anchor is None or anchor.year < 2000 or anchor.year > 2100:
        return go("/calendar")

    earliest = cp.earliest_day(athlete_id, today)
    first, last, count_first, count_last = cv.period(view, anchor)
    days, counted = cv.days(athlete_id, view, anchor, today)
    plans, counted_sessions = cp.enrich_days(athlete_id, days, first, last, count_first, count_last, today)

    shown_acts = [a for d in days for a in d.activities] + [
        p.ride for d in days for p in plans[d.day].planned if p.ride
    ]
    shown_sports = cv.sports_present(shown_acts)
    hidden, ticked = _filter_state(request, shown_sports)

    counted_sports = cv.sports_present(counted)
    totals_sport = params.get("totals")
    if totals_sport not in counted_sports:
        totals_sport = None
    period_totals = cv.totals(counted, totals_sport)
    period_planned_s = cp.planned_seconds(counted_sessions, totals_sport)

    if params.get("pick") == "1":
        request.session[WEEKLY_KEY] = params.get("weekly") == "1"
    weekly_ticked = request.session.get(WEEKLY_KEY, True) is not False

    weeks = []
    for i in range(0, len(days), 7):
        week_days = days[i : i + 7]
        week_acts = [a for d in week_days for a in d.activities] + [
            p.ride for d in week_days for p in plans[d.day].planned if p.ride
        ]
        week_planned_s = cp.planned_seconds([p.session for d in week_days for p in plans[d.day].planned], totals_sport)
        weeks.append(
            {
                "days": week_days,
                "heading": cv.week_heading(week_days[0].day),
                "totals": cp.format_totals_with_plan(cv.totals(week_acts, totals_sport), week_planned_s),
            }
        )

    back = _link(view, anchor, totals_sport)
    raw_plan = coach.open_plan(athlete_id)
    open_plan = _plan_card.enrich_card(athlete_id, raw_plan, today) if raw_plan else None
    prev_step = cv.step(view, anchor, -1)
    next_step = cv.step(view, anchor, 1)
    prev_link = None if first <= earliest or prev_step.year < 2000 else _link(view, prev_step, totals_sport)
    next_link = None if next_step.year > 2100 else _link(view, next_step, totals_sport)
    return render(
        request,
        "calendar.html",
        me=me,
        view=view,
        anchor=anchor,
        today=today,
        back=back,
        back_query=urlencode({"back": back}),
        heading=cv.title(view, anchor),
        open_plan=open_plan,
        weeks=weeks,
        plans=plans,
        chooser=chooser,
        weekly=weekly_ticked and view == "month",
        weekly_ticked=weekly_ticked,
        hidden=hidden,
        ticked=ticked,
        categories=cp.CATEGORIES,
        shown_sports=[(s, cv.sport_name(s)) for s in shown_sports],
        counted_sports=[(s, cv.sport_name(s)) for s in counted_sports],
        totals_sport=totals_sport,
        totals=period_totals,
        totals_text=cp.format_totals_with_plan(period_totals, period_planned_s),
        links={
            "prev": prev_link,
            "next": next_link,
            "today": _link(view, today, totals_sport),
            "week": _link("week", _week_anchor(view, anchor, today), totals_sport),
            "month": _link("month", anchor, totals_sport),
        },
        totals_label="Week Totals" if view == "week" else "Month Totals",
    )


@router.get("/calendar")
def calendar_page(request: Request):
    me = need_user(request)
    return render_calendar(request, me)


@router.post("/calendar/plan-ahead")
def calendar_plan_ahead(request: Request):
    """Open a new planning chat thread (no coach call until the athlete presses Send)."""
    me = need_user(request)
    tid = coach.new_plan_thread(me["id"])
    return go(f"/coach?thread={tid}")


def _safe_back(value: str | None) -> str:
    if value and value.startswith("/calendar") and not value.startswith("//"):
        return value
    return "/calendar"


def _day_diary(athlete_id: int, on: date, today: date) -> dict:
    h_rows = health.days(athlete_id, on, on)
    m = cv.morning_from(h_rows[0]) if h_rows else None
    weight = cv.weights_between(athlete_id, on, on).get(on)
    health_rows = [
        ("Resting HR", f"{science.dec(m.resting_hr, 0)} bpm" if m and m.resting_hr is not None else "—"),
        ("HRV overnight", f"{science.dec(m.hrv_ms, 0)} ms" if m and m.hrv_ms is not None else "—"),
        ("Sleep", science.hm(m.sleep_s) if m and m.sleep_s is not None else "—"),
        ("Weight", f"{science.dec(weight, 1)} kg" if weight is not None else "—"),
    ]
    if m and m.overnight_hr is not None:
        health_rows.append(("Overnight avg HR", f"{science.dec(m.overnight_hr, 0)} bpm"))
    if m and m.breathing_brpm is not None:
        health_rows.append(("Breathing rate", f"{science.dec(m.breathing_brpm, 1)} brpm"))
    if m and m.steps is not None:
        health_rows.append(("Steps", science.dec(m.steps, 0)))

    t_day = trends.day(athlete_id, on)
    load_rows = [
        ("Day TRIMP", science.dec(t_day["trimp"], 1) if t_day and t_day.get("trimp") is not None else "—"),
        ("Fitness", science.dec(t_day["fitness"], 1) if t_day and t_day.get("fitness") is not None else "—"),
        ("Fatigue", science.dec(t_day["fatigue"], 1) if t_day and t_day.get("fatigue") is not None else "—"),
        ("Form", science.dec(t_day["form"], 1, sign=True) if t_day and t_day.get("form") is not None else "—"),
    ]
    raw = list(reversed(activities.list(athlete_id, on.isoformat(), on.isoformat())))
    acts = [cv.build_activity(athlete_id, r) for r in raw]
    plan = cp.day_plan(athlete_id, on, today, acts)
    return {
        "day": on,
        "title": cv.long_day(on),
        "health_rows": health_rows,
        "load_rows": load_rows,
        "activities": acts,
        "planned": plan["planned"],
        "notes": plan["notes"],
        "goals": plan["goals"],
        "rides": plan["rides"],
    }


@router.get("/calendar/day/{day_str}")
def calendar_day(request: Request, day_str: str, back: str = "/calendar", part: int = 0):
    """One day's diary: as a pop-out dialog (part=1 via static/popout.js), or its own full page."""
    me = need_user(request)
    try:
        on = date.fromisoformat(day_str)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Day not found.") from exc
    if on.year < 2000 or on.year > 2100:
        raise HTTPException(status_code=404, detail="Day not found.")
    today = datetime.now(athletes.zone(me["id"])).date()
    diary = _day_diary(me["id"], on, today)
    return render(
        request,
        "_cal_day_pop.html" if part else "calendar_day.html",
        me=me,
        diary=diary,
        back=_safe_back(back),
        part=bool(part),
    )
