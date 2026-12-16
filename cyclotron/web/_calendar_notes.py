"""Calendar note routes: add, view pop-up, edit (replacement row), and delete (v1 routes/calendar.py)."""

from datetime import date, datetime
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.web import _calendar_view as cv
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


def _note_form(request: Request, me: dict, values: dict, note_id: int | None, back: str, problem: str = ""):
    day = _parse_day(values.get("date", ""))
    response = render(
        request,
        "calendar_note.html",
        me=me,
        values=values,
        note_id=note_id,
        back=_back_to(back, day),
        problem=problem,
    )
    if problem:
        response.status_code = 422
    return response


@router.get("/calendar/add/note", response_class=HTMLResponse)
def add_note_page(request: Request, date: str = "", back: str = ""):
    """The calendar note form: title, note, and date."""
    me = need_user(request)
    day = _parse_day(date) or _today(me["id"])
    return _note_form(request, me, {"title": "", "note": "", "date": day.isoformat()}, None, back)


@router.post("/calendar/notes", dependencies=[Depends(verify_csrf)])
def create_note(
    request: Request, title: str = Form(""), note: str = Form(""), date: str = Form(""), back: str = Form("")
):
    """Save a new calendar note."""
    me = need_user(request)
    day = _parse_day(date)
    if day is None:
        return _note_form(
            request, me, {"title": title, "note": note, "date": date}, None, back, "Choose the note's date."
        )
    try:
        calendar.add_note(me["id"], day, title, note)
    except ValueError as exc:
        return _note_form(request, me, {"title": title, "note": note, "date": date}, None, back, str(exc))
    flash(request, f"Note added to {cv.long_day(day)}.")
    return go(_back_to(back, day))


@router.get("/calendar/notes/{note_id}", response_class=HTMLResponse)
def note_popup(request: Request, note_id: int, back: str = "", part: int = 0):
    """A calendar note's pop-up."""
    me = need_user(request)
    found = calendar.note(me["id"], note_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    on = date.fromisoformat(found["local_date"])
    pop = {
        "kind": "note",
        "title": found["title"],
        "date": cv.long_day(on),
        "notes": found["note"],
        "id": found["id"],
    }
    return render(
        request,
        "_cal_pop.html" if part else "calendar_pop.html",
        me=me,
        pop=pop,
        back=_back_to(back, on),
        part=bool(part),
    )


@router.get("/calendar/notes/{note_id}/edit", response_class=HTMLResponse)
def edit_note_page(request: Request, note_id: int, back: str = ""):
    """The note form pre-filled with an existing note."""
    me = need_user(request)
    found = calendar.note(me["id"], note_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    values = {"title": found["title"], "note": found["note"], "date": found["local_date"]}
    return _note_form(request, me, values, note_id, back)


@router.post("/calendar/notes/{note_id}", dependencies=[Depends(verify_csrf)])
def update_note(
    request: Request,
    note_id: int,
    title: str = Form(""),
    note: str = Form(""),
    date: str = Form(""),
    back: str = Form(""),
):
    """Edit a calendar note by writing a replacement row."""
    me = need_user(request)
    day = _parse_day(date)
    if day is None:
        return _note_form(
            request, me, {"title": title, "note": note, "date": date}, note_id, back, "Choose the note's date."
        )
    try:
        calendar.edit_note(me["id"], note_id, day, title, note)
    except ValueError as exc:
        return _note_form(request, me, {"title": title, "note": note, "date": date}, note_id, back, str(exc))
    except LookupError:
        flash(request, "That note isn't on your calendar any more.")
        return go(_back_to(back))
    flash(request, "Note saved.")
    return go(_back_to(back, day))


@router.post("/calendar/notes/{note_id}/delete", dependencies=[Depends(verify_csrf)])
def delete_note(request: Request, note_id: int, back: str = Form("")):
    """Delete a calendar note (marks replaced_utc)."""
    me = need_user(request)
    done = calendar.delete_note(me["id"], note_id)
    flash(request, "Note deleted." if done else "That note isn't on your calendar any more.")
    return go(_back_to(back))
