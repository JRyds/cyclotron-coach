"""End-to-end tests for /workouts library, builder, detail, duplicate, delete, and Add to Calendar."""

import re
from datetime import date, timedelta

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m
    return m.group(1)


def _save_payload(csrf: str, *, name: str = "Sweet Spot 2x15", duration: str = "15:00", pkind: str = "power_pct_ftp"):
    return {
        "csrf_token": csrf,
        "action": "save",
        "name": name,
        "notes": "Keep cadence smooth.",
        "intent": "steady",
        "items": "1",
        "i0-item": "step",
        "i0-type": "active",
        "i0-duration_kind": "time",
        "i0-duration": duration,
        "i0-note": "Hold steady",
        "i0-p-kind": pkind,
        "i0-p-plow": "88",
        "i0-p-phigh": "94",
        "i0-s-kind": "open",
    }


def test_workouts_requires_login(client):
    assert client.get("/workouts", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/workouts/new", follow_redirects=False).headers["location"] == "/login"


def test_library_builder_save_view_edit_duplicate_schedule_and_delete(signed_in):
    athletes.add_value(1, "ftp", 250, "settings", date(2026, 12, 1))
    athletes.add_value(1, "max_hr", 190, "settings", date(2026, 12, 1))

    # Calendar top bar links to /workouts
    cal = signed_in.get("/calendar")
    assert cal.status_code == 200
    assert 'href="/workouts"' in cal.text

    # Empty library
    empty = signed_in.get("/workouts")
    assert empty.status_code == 200
    assert "No workouts yet" in empty.text

    # Builder page loads with defaults and hashed builder.js
    new_page = signed_in.get("/workouts/new")
    assert new_page.status_code == 200
    assert "builder.js?v=" in new_page.text
    csrf = _csrf(new_page.text)

    # Non-ERG 3-minute rule rejects a 2:00 Bike step with power target (422)
    bad = signed_in.post("/workouts/build", data=_save_payload(csrf, duration="2:00"))
    assert bad.status_code == 422
    assert "at least 3 minutes" in bad.text

    # Builder actions (add_step, add_repeat) work without JS
    added = signed_in.post("/workouts/build", data={**_save_payload(csrf), "action": "add_repeat"})
    assert added.status_code == 200
    assert "Repeat" in added.text

    # Valid save redirects to /workouts/<id>
    saved = signed_in.post("/workouts/build", data=_save_payload(csrf), follow_redirects=False)
    assert saved.status_code == 303
    loc = saved.headers["location"]
    assert loc.startswith("/workouts/")
    wid = int(loc.rsplit("/", 1)[1])

    # Detail page shows step chart with time x-axis + hover tooltip, watts from FTP=250 (88-94% = 220-235 W), intent chip, no Download
    detail = signed_in.get(loc)
    assert detail.status_code == 200
    assert "Sweet Spot 2x15" in detail.text
    assert "220-235 W" in detail.text
    assert "Steady" in detail.text
    assert "step-chart-axis" in detail.text
    assert "step-tip" in detail.text
    assert "0:00–15:00" in detail.text
    assert "/download" not in detail.text

    # Schedule from workout page
    future = max(date(2026, 12, 20), date.today() + timedelta(days=4))
    future_str = future.isoformat()
    sched = signed_in.post(
        "/calendar/sessions",
        data={"csrf_token": _csrf(detail.text), "workout": str(wid), "date": future_str},
        follow_redirects=False,
    )
    assert sched.status_code == 303
    assert sched.headers["location"] == f"/calendar?view=month&date={future_str}"  # JP 16 Dec: back to the Calendar
    assert len(calendar.sessions(1, future, future, date.today())) == 1

    # Edit creates v2
    edit_page = signed_in.get(f"/workouts/{wid}/edit")
    assert edit_page.status_code == 200
    edited = signed_in.post(
        "/workouts/build",
        data={**_save_payload(_csrf(edit_page.text), name="Sweet Spot 2x20", duration="20:00"), "workout_id": str(wid)},
        follow_redirects=False,
    )
    assert edited.status_code == 303
    assert calendar.workout(1, wid).version_no == 2

    # Duplicate
    dup = signed_in.post(
        f"/workouts/{wid}/duplicate",
        data={"csrf_token": _csrf(detail.text)},
        follow_redirects=False,
    )
    assert dup.status_code == 303
    assert dup.headers["location"] != loc

    # Delete confirmation lists upcoming date, POST deletes workout and future session
    del_page = signed_in.get(f"/workouts/{wid}/delete")
    assert del_page.status_code == 200
    assert future_str in del_page.text
    deleted = signed_in.post(
        f"/workouts/{wid}/delete", data={"csrf_token": _csrf(del_page.text)}, follow_redirects=False
    )
    assert deleted.status_code == 303
    assert calendar.workout(1, wid) is None
    assert calendar.sessions(1, future, future, date.today()) == []


def test_create_workout_from_a_calendar_day_schedules_it_and_returns_to_the_calendar(signed_in):
    """JP 16 Dec: Create a Workout from a day's + panel saves, puts the workout on that day, and goes back."""
    day = "2026-12-23"
    back = "/calendar?view=month&date=2026-12-16"
    panel = signed_in.get(f"/calendar/add/workout?date={day}")
    assert f"/workouts/new?date={day}&amp;back=" in panel.text

    form = signed_in.get("/workouts/new", params={"date": day, "back": back})
    assert 'name="plan_date" value="2026-12-23"' in form.text
    assert 'name="plan_back" value="/calendar?view=month&amp;date=2026-12-16"' in form.text

    payload = {**_save_payload(_csrf(form.text), pkind="open"), "plan_date": day, "plan_back": back}
    saved = signed_in.post("/workouts/build", data=payload, follow_redirects=False)
    assert saved.status_code == 303
    assert saved.headers["location"] == back
    sessions = calendar.sessions(1, date(2026, 12, 23), date(2026, 12, 23), date(2026, 12, 16))
    assert [s.workout.name for s in sessions] == ["Sweet Spot 2x15"]
    assert "Added to calendar on 23 Dec 2026" in signed_in.get(back).text

    # Opened from the Workouts page it behaves as before: no session, lands on the workout.
    plain = signed_in.get("/workouts/new")
    assert "plan_date" not in plain.text
    saved = signed_in.post(
        "/workouts/build", data=_save_payload(_csrf(plain.text), name="Plain"), follow_redirects=False
    )
    assert saved.headers["location"].startswith("/workouts/")
    assert len(calendar.sessions(1, date(2026, 12, 1), date(2026, 12, 31), date(2026, 12, 16))) == 1
