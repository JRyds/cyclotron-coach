"""Web test for Part C: workout builder refuses distance step without ERG and accepts with ERG on."""

from datetime import date

from cyclotron.athletes import api as athletes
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
