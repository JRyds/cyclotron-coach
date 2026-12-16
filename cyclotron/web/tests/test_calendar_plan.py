"""End-to-end tests for Milestone 2 part 2: Calendar planned sessions, chooser, pop-ups, notes, goals, and totals."""

import re
from datetime import date, datetime, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.platform import api as platform
from tests import fit_samples


def _today() -> date:
    return datetime.now(athletes.zone(1)).date()


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m
    return m.group(1)


def _add_ride(garmin_id: str, name: str = "Morning Ride") -> tuple[int, date]:
    rel = f"fit/1/{garmin_id}.fit"
    path = platform.data_path() / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    aid = activities.add_from_fit(1, garmin_id, rel, {"activityName": name})
    analysis.process(1, aid)
    return aid, date.fromisoformat(activities.get(1, aid)["local_date"])


def _save_workout(name: str = "Tempo 45", duration_s: int = 2700, intent: str = "steady") -> int:
    w = calendar.Workout(
        name=name,
        notes="Hold steady cadence.",
        intent=intent,
        items=[calendar.Step(type="active", duration_kind="time", duration_s=duration_s)],
    )
    wid = calendar.save_workout(1, None, w, _today())
    assert isinstance(wid, int)
    return wid


def test_chooser_schedule_reschedule_remove_and_planned_totals(signed_in):
    today = _today()
    future = today + timedelta(days=2)
    later = today + timedelta(days=4)
    wid = _save_workout("Threshold 2x15", duration_s=3600)

    # Open Workout chooser side panel for future day
    chooser = signed_in.get(f"/calendar/add/workout?date={future.isoformat()}&view=month")
    assert chooser.status_code == 200
    assert "cal-with-panel" in chooser.text
    assert "Threshold 2x15" in chooser.text
    assert f'data-workout="{wid}"' in chooser.text
    assert "calendar.js?v=" in chooser.text
    csrf = _csrf(chooser.text)

    # Schedule via chooser form
    back = f"/calendar?view=month&date={future.isoformat()}"
    sched = signed_in.post(
        "/calendar/sessions",
        data={"csrf_token": csrf, "workout": str(wid), "date": future.isoformat(), "back": back},
        follow_redirects=False,
    )
    assert sched.status_code == 303
    assert sched.headers["location"] == back

    # Calendar shows planned card (draggable), planned time in totals, and future Next link
    cal = signed_in.get(back)
    assert cal.status_code == 200
    assert "Threshold 2x15" in cal.text
    assert 'draggable="true"' in cal.text
    assert "(1:00:00 planned)" in cal.text

    # Session pop-up (both fragment and full page)
    s = calendar.sessions(1, future, future, today)[0]
    frag = signed_in.get(f"/calendar/sessions/{s.id}?part=1&back={back}")
    assert frag.status_code == 200
    assert "<!DOCTYPE html>" not in frag.text
    assert "Reschedule to" in frag.text
    assert "Remove from Calendar" in frag.text
    assert "/download" not in frag.text

    # Reschedule to past date is rejected; reschedule to future date succeeds
    bad_move = signed_in.post(
        f"/calendar/sessions/{s.id}/move",
        data={"csrf_token": _csrf(frag.text), "date": (today - timedelta(days=1)).isoformat(), "back": back},
        follow_redirects=False,
    )
    assert bad_move.status_code == 303
    assert len(calendar.sessions(1, future, future, today)) == 1

    moved = signed_in.post(
        f"/calendar/sessions/{s.id}/move",
        data={"csrf_token": _csrf(frag.text), "date": later.isoformat(), "back": back},
        follow_redirects=False,
    )
    assert moved.status_code == 303
    assert calendar.sessions(1, future, future, today) == []
    moved_s = calendar.sessions(1, later, later, today)[0]

    # Remove session
    removed = signed_in.post(
        f"/calendar/sessions/{moved_s.id}/remove",
        data={"csrf_token": _csrf(frag.text), "back": back},
        follow_redirects=False,
    )
    assert removed.status_code == 303
    assert calendar.sessions(1, later, later, today) == []

    # Open-ended workout shows compact "15:00+" on grid card and full duration in Session pop-up
    open_w = calendar.Workout(
        name="Warmup + 15",
        items=[
            calendar.Step(type="warmup", duration_kind="lap_press"),
            calendar.Step(type="active", duration_kind="time", duration_s=900),
        ],
    )
    open_wid = calendar.save_workout(1, None, open_w, today)
    open_sid = calendar.schedule(1, open_wid, future, today)
    cal_open = signed_in.get(back)
    assert '<span class="cal-detail">15:00+</span>' in cal_open.text
    pop_open = signed_in.get(f"/calendar/sessions/{open_sid}?part=1")
    assert "15:00 + 1 lap button step" in pop_open.text


def test_match_on_today_and_past_unmatch_and_day_popup(signed_in, monkeypatch):
    from cyclotron.web import _calendar_sessions as cs

    today = _today()
    wid = _save_workout("Z2 Endurance", duration_s=3600, intent="easy")

    # Add two rides on the sample FIT date (in the past relative to real today)
    r_one, ride_day = _add_ride("cal-one", name="Lunch Spin")
    r_two, _ = _add_ride("cal-two", name="Evening Spin")
    s_past = calendar.schedule(1, wid, ride_day, today)

    # Calendar on ride_day's month shows Missed badge on past unmatched session
    cal = signed_in.get(f"/calendar?view=month&date={ride_day.isoformat()}")
    assert cal.status_code == 200
    assert 'data-state="missed"' in cal.text
    assert "Missed" in cal.text

    # Day pop-up on past day shows Planned vs done (Missed) + Match form
    day_pop = signed_in.get(f"/calendar/day/{ride_day.isoformat()}?part=1")
    assert day_pop.status_code == 200
    assert "Planned vs done" in day_pop.text
    assert "Missed" in day_pop.text
    assert "Lunch Spin" in day_pop.text

    # Pretend today == ride_day: Session pop-up on TODAY offers Match a ride from that day (fixes v1 gap)
    monkeypatch.setattr(cs, "_today", lambda _aid: ride_day)
    pop_today = signed_in.get(f"/calendar/sessions/{s_past}")
    assert pop_today.status_code == 200
    assert "Missed: no ride was matched to it." not in pop_today.text
    assert "Match a ride from that day" in pop_today.text
    assert "Lunch Spin" in pop_today.text
    csrf = _csrf(pop_today.text)

    # Match today's session by hand -> copies intent onto ride, renders merged card & Unmatch button
    matched = signed_in.post(
        f"/calendar/sessions/{s_past}/match",
        data={"csrf_token": csrf, "activity": str(r_one), "back": f"/calendar?view=month&date={ride_day.isoformat()}"},
        follow_redirects=False,
    )
    assert matched.status_code == 303
    assert activities.get_input(1, r_one)["label"] == "easy"

    done_pop = signed_in.get(f"/calendar/sessions/{s_past}?part=1")
    assert done_pop.status_code == 200
    assert "Open activity" in done_pop.text
    assert "Unmatch" in done_pop.text

    # Unmatch leaves ride intent untouched (decision 3)
    unmatched = signed_in.post(
        f"/calendar/sessions/{s_past}/unmatch",
        data={"csrf_token": _csrf(done_pop.text), "back": "/calendar"},
        follow_redirects=False,
    )
    assert unmatched.status_code == 303
    assert calendar.session(1, s_past, today).activity_id is None
    assert activities.get_input(1, r_one)["label"] == "easy"
    assert r_two > 0


def test_notes_dated_goals_and_category_filters(signed_in):
    today = _today()
    goal_day = today + timedelta(days=1)
    athletes.save_coach_profile(
        1,
        {"goals": {"goals": [{"type": "event", "by": goal_day.isoformat(), "text": "Alpe d'Huez Gran Fondo"}]}},
        source="settings",
    )

    # Add note form + validation (empty title -> 422); verify note form itself carries a non-empty CSRF token
    form_page = signed_in.get(f"/calendar/add/note?date={today.isoformat()}")
    assert form_page.status_code == 200
    note_form_match = re.search(
        r'action="/calendar/notes"[^>]*>\s*<input type="hidden" name="csrf_token" value="([^"]+)"', form_page.text
    )
    assert note_form_match and note_form_match.group(1)
    csrf = note_form_match.group(1)
    bad = signed_in.post(
        "/calendar/notes",
        data={"csrf_token": csrf, "title": "   ", "note": "No title", "date": today.isoformat()},
    )
    assert bad.status_code == 422

    # Save valid note
    created = signed_in.post(
        "/calendar/notes",
        data={"csrf_token": csrf, "title": "Core strength", "note": "30 min mat work", "date": today.isoformat()},
        follow_redirects=False,
    )
    assert created.status_code == 303
    note_id = calendar.notes(1, today, today)[0]["id"]

    # Calendar shows both the note and the dated goal
    cal = signed_in.get(f"/calendar?view=month&date={today.isoformat()}")
    assert cal.status_code == 200
    assert "Core strength" in cal.text
    assert "Alpe d&#39;Huez Gran Fondo" in cal.text or "Alpe d'Huez Gran Fondo" in cal.text

    # Day pop-up shows Notes and Goals
    day_goal = signed_in.get(f"/calendar/day/{goal_day.isoformat()}?part=1")
    assert day_goal.status_code == 200
    assert "Goals" in day_goal.text
    day_note = signed_in.get(f"/calendar/day/{today.isoformat()}?part=1")
    assert "Core strength" in day_note.text

    # Filter out Notes and Goals
    filtered = signed_in.get(f"/calendar?view=month&date={today.isoformat()}&filter=1&show=load&show=weigh")
    assert filtered.status_code == 200
    assert "Core strength" not in filtered.text
    assert "Alpe d" not in filtered.text

    # Note pop-up, edit (writes replacement row), and delete
    npop = signed_in.get(f"/calendar/notes/{note_id}?part=1")
    assert npop.status_code == 200
    assert "30 min mat work" in npop.text
    edit_page = signed_in.get(f"/calendar/notes/{note_id}/edit")
    assert edit_page.status_code == 200
    edited = signed_in.post(
        f"/calendar/notes/{note_id}",
        data={
            "csrf_token": _csrf(edit_page.text),
            "title": "Mobility & core",
            "note": "Updated",
            "date": today.isoformat(),
        },
        follow_redirects=False,
    )
    assert edited.status_code == 303
    new_note = calendar.notes(1, today, today)[0]
    assert new_note["id"] != note_id and new_note["title"] == "Mobility & core"

    deleted = signed_in.post(
        f"/calendar/notes/{new_note['id']}/delete",
        data={"csrf_token": _csrf(edit_page.text), "back": "/calendar"},
        follow_redirects=False,
    )
    assert deleted.status_code == 303
    assert calendar.notes(1, today, today) == []


def test_web_unmatch_sticks_after_scheduling_another_session(signed_in):
    rel = "fit/1/named.fit"
    path = platform.data_path() / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.workout_ride())
    aid = activities.add_from_fit(1, "named", rel, {"activityName": "Ramp"})
    ride_day = date.fromisoformat(activities.get(1, aid)["local_date"])
    wid = _save_workout("Made-up ramp", duration_s=1800)
    sid = calendar.schedule(1, wid, ride_day, ride_day)
    assert calendar.match(1) == 1
    pop = signed_in.get(f"/calendar/sessions/{sid}?part=1")
    csrf = _csrf(pop.text)
    un = signed_in.post(f"/calendar/sessions/{sid}/unmatch", data={"csrf_token": csrf}, follow_redirects=False)
    assert un.status_code == 303
    sched = signed_in.post(
        "/calendar/sessions",
        data={"csrf_token": csrf, "workout": str(wid), "date": ride_day.isoformat(), "back": "/calendar"},
        follow_redirects=False,
    )
    assert sched.status_code == 303
    assert all(s.activity_id is None for s in calendar.sessions(1, ride_day, ride_day, ride_day))
