"""Workout library, detail, builder, duplicate, and delete routes (v1 routes/workouts.py)."""

from datetime import date, datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import api as coach
from cyclotron.web import _workout_chart as wchart, _workout_form as wform
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter()


def _today(athlete_id: int) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _date_text(athlete_id: int, utc: str) -> str:
    local = datetime.fromisoformat(utc).astimezone(athletes.zone(athlete_id))
    return f"{local.day} {local:%b %Y}"


def _builder(request: Request, me: dict, draft: dict, workout_id: int | None, problems=None, status_code: int = 200):
    today = _today(me["id"])
    figures = wchart.figures_for(me["id"], today)
    workout, _ = wform.check(draft, figures["erg"])
    problems = problems or {}
    for n, item in enumerate(draft["items"]):
        steps = (
            [(f"i{n}s{m}", s) for m, s in enumerate(item["steps"])] if item["item"] == "repeat" else [(f"i{n}", item)]
        )
        for key, s in steps:
            s["summary"] = wchart.summary(s, figures)
            s["beside"] = wchart.beside(s, figures)
            s["open"] = s["type"] not in ("warmup", "cooldown") or key in problems
    response = render(
        request,
        "workout_edit.html",
        me=me,
        draft=draft,
        workout_id=workout_id,
        problems=problems,
        bars=calendar.chart(workout) if workout else [],
        duration=calendar.duration_text(workout) if workout else "",
        figures=figures,
        step_types=calendar.STEP_TYPES,
        durations=wform.DURATIONS,
        target_kinds=calendar.TARGET_KINDS,
        zone_options=wchart.zone_options(figures),
        intent_groups=[("Intent", activities.INTENTS), ("Tests", activities.TESTS)],
        limits={
            "name": calendar.NAME_MAX,
            "notes": calendar.NOTES_MAX,
            "note": calendar.NOTE_MAX,
            "power": calendar.POWER_PCT_RANGE,
            "hr": calendar.HR_PCT_RANGE,
        },
    )
    response.status_code = status_code
    return response


@router.get("/workouts", response_class=HTMLResponse)
def library(request: Request):
    """The workout library."""
    me = need_user(request)
    stored = calendar.workouts(me["id"])
    rows = [
        {
            "id": s.id,
            "name": s.workout.name,
            "duration": calendar.duration_text(s.workout),
            "edited": _date_text(me["id"], s.updated_utc),
            "created": _date_text(me["id"], s.created_utc),
        }
        for s in stored
    ]
    return render(request, "workouts.html", me=me, rows=rows)


@router.get("/workouts/new", response_class=HTMLResponse)
def new(request: Request):
    """The builder with a default cycling workout."""
    me = need_user(request)
    return _builder(request, me, wform.draft_from(calendar.new_workout()), None)


@router.get("/workouts/{workout_id}", response_class=HTMLResponse)
def workout_page(request: Request, workout_id: int):
    """One workout's detail page."""
    me = need_user(request)
    stored = calendar.workout(me["id"], workout_id)
    if stored is None:
        flash(request, "That workout isn't in your library.")
        return go("/workouts")
    today = _today(me["id"])
    figs = calendar.workout_figures(me["id"], stored.workout, today)
    return render(
        request,
        "workout.html",
        me=me,
        workout_id=stored.id,
        workout=stored.workout,
        intent=activities.LABEL_NAMES.get(stored.workout.intent),
        steps=figs["steps"],
        bars=calendar.chart(stored.workout),
        duration=calendar.duration_text(stored.workout),
        figures=figs,
        edited=_date_text(me["id"], stored.updated_utc),
        created=_date_text(me["id"], stored.created_utc),
        today=today.isoformat(),
    )


@router.get("/workouts/{workout_id}/edit", response_class=HTMLResponse)
def edit(request: Request, workout_id: int):
    """The builder with a stored workout."""
    me = need_user(request)
    stored = calendar.workout(me["id"], workout_id)
    if stored is None:
        flash(request, "That workout isn't in your library.")
        return go("/workouts")
    return _builder(request, me, wform.draft_from(stored.workout), stored.id)


@router.post("/workouts/build", response_class=HTMLResponse, dependencies=[Depends(verify_csrf)])
async def build(request: Request):
    """Save a workout from the builder, apply a builder button, or show errors."""
    me = need_user(request)
    form = await request.form()
    raw_id = str(form.get("workout_id", ""))
    workout_id = int(raw_id) if raw_id.isdigit() else None
    if workout_id is not None and calendar.workout(me["id"], workout_id) is None:
        flash(request, "That workout isn't in your library.")
        return go("/workouts")
    action = str(form.get("action", "save"))
    if not wform.ACTION.match(action):
        action = "save"
    draft = wform.draft_from_form(form)
    if action != "save":
        wform.apply(draft, action)
        return _builder(request, me, draft, workout_id)
    today = _today(me["id"])
    workout, problems = wform.check(draft, wchart.figures_for(me["id"], today)["erg"])
    if workout is None:
        return _builder(request, me, draft, workout_id, problems, status_code=422)
    saved_id = calendar.save_workout(me["id"], workout_id, workout, today)
    if isinstance(saved_id, list):
        return _builder(request, me, draft, workout_id, {"workout": [p.message for p in saved_id]}, status_code=422)
    flash(request, f"Workout saved: {workout.name}.")
    return go(f"/workouts/{saved_id}")


@router.post("/workouts/{workout_id}/duplicate", dependencies=[Depends(verify_csrf)])
def duplicate(request: Request, workout_id: int):
    """Copy a workout and open the copy."""
    me = need_user(request)
    copy_id = calendar.duplicate_workout(me["id"], workout_id)
    if copy_id is None:
        flash(request, "That workout isn't in your library.")
        return go("/workouts")
    flash(request, "Workout duplicated.")
    return go(f"/workouts/{copy_id}")


@router.get("/workouts/{workout_id}/delete", response_class=HTMLResponse)
def delete_page(request: Request, workout_id: int):
    """Ask before deleting: list upcoming sessions that will be removed."""
    me = need_user(request)
    stored = calendar.workout(me["id"], workout_id)
    if stored is None:
        flash(request, "That workout isn't in your library.")
        return go("/workouts")
    future = calendar.future_sessions(me["id"], workout_id, _today(me["id"]))
    return render(
        request,
        "workout_delete.html",
        me=me,
        workout_id=workout_id,
        workout_name=stored.workout.name,
        future=future,
    )


@router.post("/workouts/{workout_id}/delete", dependencies=[Depends(verify_csrf)])
def delete(request: Request, workout_id: int):
    """Delete a workout and remove its unmatched sessions from today onward."""
    me = need_user(request)
    done = calendar.delete_workout(me["id"], workout_id, _today(me["id"]))
    flash(request, "Workout deleted." if done else "That workout isn't in your library.")
    return go("/workouts")


@router.post("/calendar/sessions", dependencies=[Depends(verify_csrf)])
async def add_to_calendar(request: Request):
    """Schedule a workout from its page (Add to Calendar on <date>)."""
    me = need_user(request)
    form = await request.form()
    raw_id = str(form.get("workout", ""))
    raw_date = str(form.get("date", ""))
    if not raw_id.isdigit():
        flash(request, "Choose a workout to schedule.")
        return go("/workouts")
    workout_id = int(raw_id)
    try:
        day = date.fromisoformat(raw_date)
    except ValueError:
        flash(request, "Choose a valid date.")
        return go(f"/workouts/{workout_id}")
    today = _today(me["id"])
    try:
        calendar.schedule(me["id"], workout_id, day, today)
    except LookupError:
        flash(request, "That workout isn't in your library.")
        return go("/workouts")
    calendar.match(me["id"], noted=coach.noted_activities(me["id"]))
    flash(request, f"Added to calendar on {day.day} {day:%b %Y}.")
    return go(f"/workouts/{workout_id}")
