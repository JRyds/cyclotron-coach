"""Tests for Part A, C & D3 UI: numbered question list, blank-line paragraphs, and builder non-ERG distance refusal."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.coach import _store
from cyclotron.web.tests.conftest import token


def test_workout_builder_refuses_distance_step_without_erg_and_accepts_with_erg(signed_in):
    csrf_token = token(signed_in.get("/workouts/new"))
    form = {
        "csrf_token": csrf_token,
        "action": "save",
        "name": "Distance Effort",
        "intent": "steady",
        "notes": "",
        "items": "1",
        "i0-item": "step",
        "i0-type": "active",
        "i0-duration_kind": "distance",
        "i0-distance": "5.0",
        "i0-p-kind": "open",
        "i0-s-kind": "open",
        "i0-note": "",
    }
    # ERG unknown/off -> 422 with the new message
    resp_off = signed_in.post("/workouts/build", data=form)
    assert resp_off.status_code == 422
    assert "Use time steps of 3 minutes or more, not distance or calories." in resp_off.text

    # Turn ERG on -> saves and redirects to /workouts/<id>
    athletes.set_ride_setting(1, "erg", 1, date(2026, 1, 1))
    resp_on = signed_in.post("/workouts/build", data=form, follow_redirects=False)
    assert resp_on.status_code == 303
    assert resp_on.headers["location"].startswith("/workouts/")


def test_coach_chat_renders_questions_as_numbered_list_and_keeps_paragraphs(signed_in):
    tid = _store.new_thread(1, "plan")
    _store.add_message(1, tid, "athlete", "chat", "Plan my next two weeks")
    _store.add_message(
        1,
        tid,
        "coach",
        "chat",
        "Before I draw the plan, two quick questions.",
        {
            "figures": [],
            "choices": [],
            "questions": ["Which days do you lift this week?", "Any other activities planned?"],
        },
    )
    _store.add_message(1, tid, "athlete", "chat", "I lift Tuesday and walk daily.")
    _store.add_message(
        1,
        tid,
        "coach",
        "chat",
        "First paragraph explaining the week.\n\nSecond paragraph on recovery.\n\nThird paragraph on pacing.",
        {"figures": [], "choices": [], "questions": []},
    )

    resp = signed_in.get(f"/coach?thread={tid}")
    assert resp.status_code == 200
    assert '<ol class="bubble-questions">' in resp.text
    assert "<li>Which days do you lift this week?</li>" in resp.text
    assert "<li>Any other activities planned?</li>" in resp.text
    # No empty <ol> rendered on the second coach reply
    assert resp.text.count('<ol class="bubble-questions">') == 1
    # Blank lines preserved inside .bubble-text (which has white-space: pre-wrap in style.css)
    assert (
        '<div class="bubble-text">First paragraph explaining the week.\n\n'
        "Second paragraph on recovery.\n\nThird paragraph on pacing.</div>" in resp.text
    )
