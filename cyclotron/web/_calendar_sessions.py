"""Calendar session routes: Add Workout chooser, schedule, Session pop-up, reschedule, remove, match, Unmatch."""

from datetime import date, datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import api as coach
from cyclotron.science import api as science
from cyclotron.web import _calendar as cal_page, _calendar_plan as cp, _calendar_view as cv
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter()


def _today(athlete_id: int) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _parse_day(value: str) -> date | None:
    try:
        d = date.fromisoformat((value or "").strip())
    except ValueError:
        return None
    return d if 2000 <= d.year <= 2100 else None


def _back_to(back: str, day: date | None = None) -> str:
    if back and back.startswith("/calendar") and not back.startswith("//"):
        return back
    if day:
        return f"/calendar?{urlencode({'view': 'month', 'date': day.isoformat()})}"
    return "/calendar"


@router.get("/calendar/add/workout", response_class=HTMLResponse)
def add_workout_chooser(request: Request, date: str = "", back: str = ""):
    """Open the Calendar with the Workout Library side panel (.chooser) for one day."""
    me = need_user(request)
    today = _today(me["id"])
    day = _parse_day(date) or today
    items = [
        {"id": s.id, "name": s.workout.name, "detail": calendar.duration_text(s.workout)}
        for s in calendar.workouts(me["id"])
    ]
    chooser = {"day": day, "label": cv.long_day(day), "items": items}
    return cal_page.render_calendar(request, me, chooser=chooser, fallback_anchor=day)


@router.post("/calendar/sessions", dependencies=[Depends(verify_csrf)])
async def schedule_session(request: Request):
    """Schedule a workout on a day — from /workouts/<id>, the Calendar chooser panel, or drag-and-drop."""
    me = need_user(request)
    form = await request.form()
    raw_id = str(form.get("workout", ""))
    raw_date = str(form.get("date", ""))
    back = str(form.get("back", ""))
    if not raw_id.isdigit():
        flash(request, "Choose a workout to schedule.")
        return go(_back_to(back) if back else "/workouts")
    workout_id = int(raw_id)
    day = _parse_day(raw_date)
    if day is None:
        flash(request, "Choose a valid date.")
        return go(_back_to(back) if back else f"/workouts/{workout_id}")
    today = _today(me["id"])
    try:
        calendar.schedule(me["id"], workout_id, day, today, via="calendar" if back else "workout")
    except LookupError:
        flash(request, "That workout isn't in your library.")
        return go(_back_to(back) if back else "/workouts")
    calendar.match(me["id"], noted=coach.noted_activities(me["id"]))
    flash(request, f"Added to calendar on {day.day} {day:%b %Y}.")
    return go(_back_to(back, day) if back else f"/workouts/{workout_id}")


@router.get("/calendar/sessions/{session_id}", response_class=HTMLResponse)
def session_popup(request: Request, session_id: int, back: str = "", part: int = 0):
    """Session pop-up: details, Reschedule, Remove, Match (today or past), or Done + Unmatch."""
    me = need_user(request)
    today = _today(me["id"])
    s = calendar.session(me["id"], session_id, today)
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    on = date.fromisoformat(s.local_date)
    workout_exists = calendar.workout(me["id"], s.workout_id) is not None
    workout_link = f"/workouts/{s.workout_id}" if workout_exists else None

    if s.activity_id is not None:
        raw_ride = activities.get(me["id"], s.activity_id)
        score, score_label = cp.execution_score(me["id"], s.activity_id)
        pop = {
            "kind": "done",
            "title": s.name,
            "date": cv.long_day(on),
            "duration": s.duration,
            "notes": s.notes,
            "session": s,
            "ride": raw_ride,
            "ride_time": science.clock(raw_ride["timer_s"]) if raw_ride and raw_ride.get("timer_s") else None,
            "score": score,
            "score_label": score_label,
            "workout_link": workout_link,
        }
    else:
        live = on >= today
        rides = cp.matchable_rides(me["id"], on) if on <= today else []
        pop = {
            "kind": "session",
            "title": s.name,
            "date": cv.long_day(on),
            "day": s.local_date,
            "duration": s.duration,
            "notes": s.notes,
            "session": s,
            "live": live,
            "rides": rides,
            "workout_link": workout_link,
        }
    return render(
        request,
        "_cal_pop.html" if part else "calendar_pop.html",
        me=me,
        pop=pop,
        back=_back_to(back, on),
        part=bool(part),
    )


@router.post("/calendar/sessions/{session_id}/move", dependencies=[Depends(verify_csrf)])
def move_session(request: Request, session_id: int, date: str = Form(""), back: str = Form("")):
    """Reschedule an unmatched session to another day (>= today)."""
    me = need_user(request)
    today = _today(me["id"])
    day = _parse_day(date)
    if day is None:
        flash(request, "Choose a valid date.")
        return go(_back_to(back))
    if day < today:
        flash(request, "A session can only be moved to today or a future day.")
        return go(_back_to(back))
    try:
        calendar.move(me["id"], session_id, day, today)
    except LookupError:
        flash(request, "That session isn't on your calendar any more.")
        return go(_back_to(back))
    except ValueError as exc:
        flash(request, str(exc))
        return go(_back_to(back))
    calendar.match(me["id"], noted=coach.noted_activities(me["id"]))
    flash(request, f"Rescheduled to {day.day} {day:%b %Y}.")
    return go(_back_to(back, day))


@router.post("/calendar/sessions/{session_id}/remove", dependencies=[Depends(verify_csrf)])
def remove_session(request: Request, session_id: int, back: str = Form("")):
    """Remove a session from the calendar (keeps history)."""
    me = need_user(request)
    try:
        calendar.remove(me["id"], session_id, _today(me["id"]))
    except LookupError:
        flash(request, "That session isn't on your calendar any more.")
        return go(_back_to(back))
    flash(request, "Removed from calendar.")
    return go(_back_to(back))


@router.post("/calendar/sessions/{session_id}/match", dependencies=[Depends(verify_csrf)])
def match_session(request: Request, session_id: int, activity: str = Form(""), back: str = Form("")):
    """Match an unmatched cycling ride on the same day to this session (copies intent only if no coach note)."""
    me = need_user(request)
    if not activity.isdigit():
        flash(request, "Choose a ride to match.")
        return go(_back_to(back))
    try:
        calendar.match_by_hand(me["id"], session_id, int(activity), noted=coach.noted_activities(me["id"]))
    except (LookupError, ValueError) as exc:
        flash(request, str(exc))
        return go(_back_to(back))
    flash(request, "Ride matched to planned session.")
    return go(_back_to(back))


@router.post("/calendar/sessions/{session_id}/unmatch", dependencies=[Depends(verify_csrf)])
def unmatch_session(request: Request, session_id: int, back: str = Form("")):
    """Unmatch a matched session from its ride; leaves the ride's intent untouched (decision 3)."""
    me = need_user(request)
    done = calendar.unmatch(me["id"], session_id)
    flash(request, "Session unmatched." if done else "That session isn't matched to a ride.")
    return go(_back_to(back))
