"""The diary calendar routes (Milestone 1, ported from v1 routes/calendar.py): Week and Month views."""

from datetime import date, datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request

from cyclotron.athletes import api as athletes
from cyclotron.web import _calendar_view as cv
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
    cat_keys = [k for k, _ in cv.CATEGORIES]
    if chosen is None:
        hidden: set[str] = set()
    else:
        hidden = {c for c in cat_keys if c not in chosen}
        hidden |= {s for s in shown_sports if f"sport:{s}" not in chosen}
    ticked = len([c for c in cat_keys if c not in hidden]) + len([s for s in shown_sports if s not in hidden])
    return hidden, ticked


@router.get("/calendar")
def calendar_page(request: Request):
    me = need_user(request)
    athlete_id = me["id"]
    params = request.query_params
    view = params.get("view", "month")
    today = datetime.now(athletes.zone(athlete_id)).date()
    anchor = _anchor(params.get("date"), today)
    if view not in cv.VIEWS or anchor is None or anchor.year < 2000 or anchor.year > 2100:
        return go("/calendar")

    earliest = cv.earliest_day(athlete_id, today)
    first, last, _, _ = cv.period(view, anchor)
    days, counted = cv.days(athlete_id, view, anchor, today)
    shown_sports = cv.sports_present([a for d in days for a in d.activities])
    hidden, ticked = _filter_state(request, shown_sports)

    counted_sports = cv.sports_present(counted)
    totals_sport = params.get("totals")
    if totals_sport not in counted_sports:
        totals_sport = None
    period_totals = cv.totals(counted, totals_sport)

    if params.get("pick") == "1":
        request.session[WEEKLY_KEY] = params.get("weekly") == "1"
    weekly_ticked = request.session.get(WEEKLY_KEY, True) is not False

    weeks = []
    for i in range(0, len(days), 7):
        week_days = days[i : i + 7]
        week_items = [a for d in week_days for a in d.activities]
        weeks.append(
            {
                "days": week_days,
                "heading": cv.week_heading(week_days[0].day),
                "totals": cv.format_totals(cv.totals(week_items, totals_sport)),
            }
        )

    back = _link(view, anchor, totals_sport)
    prev_link = None if first <= earliest else _link(view, cv.step(view, anchor, -1), totals_sport)
    next_link = None if last >= today else _link(view, cv.step(view, anchor, 1), totals_sport)
    return render(
        request,
        "calendar.html",
        me=me,
        view=view,
        anchor=anchor,
        back=back,
        heading=cv.title(view, anchor),
        weeks=weeks,
        weekly=weekly_ticked and view == "month",
        weekly_ticked=weekly_ticked,
        hidden=hidden,
        ticked=ticked,
        categories=cv.CATEGORIES,
        shown_sports=[(s, cv.sport_name(s)) for s in shown_sports],
        counted_sports=[(s, cv.sport_name(s)) for s in counted_sports],
        totals_sport=totals_sport,
        totals=period_totals,
        totals_text=cv.format_totals(period_totals),
        links={
            "prev": prev_link,
            "next": next_link,
            "today": _link(view, today, totals_sport),
            "week": _link("week", _week_anchor(view, anchor, today), totals_sport),
            "month": _link("month", anchor, totals_sport),
        },
        totals_label="Week Totals" if view == "week" else "Month Totals",
    )
