"""Milestone 3 slice 3 refusal tests: every bad plan check refuses before anything is stored."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _plan_checks, _plan_part, _store
from cyclotron.coach.tests.test_coach import ride  # noqa: F401 - pytest fixture
from cyclotron.coach.tests.test_plan_slice3 import MONDAY, NEXT_MONDAY, WINDOW_END, _easy_workout, _good_plan_dict


def _check(athlete_id: int, raw: dict, package: dict, today: date = MONDAY) -> list[str]:
    _, problems = _plan_checks.check_plan(athlete_id, raw, package, _checks.paths(package), today)
    return problems


def test_refuses_basis_and_figure_violations(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}

    # 1. Week without a basis
    no_basis = _good_plan_dict(ride)
    del no_basis["weeks"][0]["basis"]
    assert any("basis" in p.lower() for p in _check(1, no_basis, package))

    # 2. Ride id not in the package's last 14 days
    bad_ride = _good_plan_dict(ride)
    bad_ride["weeks"][0]["basis"] = {"ride": 99999}
    assert any("99999" in p for p in _check(1, bad_ride, package))

    # 3. No figure cited
    no_fig = _good_plan_dict(ride)
    no_fig["weeks"][0]["figures"] = []
    assert any("at least one figure" in p for p in _check(1, no_fig, package))

    # 4. Figure not in the package
    bad_fig = _good_plan_dict(ride)
    bad_fig["weeks"][0]["figures"] = ["plan.rides.0.made_up_metric"]
    assert any("made_up_metric" in p for p in _check(1, bad_fig, package))

    # 5. typical_week when there was a ride in the last 14 days
    typ = _good_plan_dict(ride)
    typ["weeks"][0]["basis"] = {"typical_week": True}
    assert any("typical_week" in p for p in _check(1, typ, package))


def test_refuses_third_week_and_window_violations(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}

    # 6. A third week (and week outside the window)
    third = _good_plan_dict(ride)
    third["weeks"].append(
        {
            "start": "2026-01-19",
            "reason": "Week 3 should be refused.",
            "basis": {"ride": ride},
            "figures": ["plan.rides.0.load.tss"],
        }
    )
    probs = _check(1, third, package)
    assert any("at most 2 weeks" in p for p in probs)
    assert any("outside the plan window" in p for p in probs)

    # 7. Change date outside the window
    outside_change = _good_plan_dict(ride)
    outside_change["changes"].append({"kind": "add", "date": "2026-01-20", "workout": "w1"})
    probs = _check(1, outside_change, package)
    assert any("2026-01-20" in p for p in probs)

    # 8. Change date inside window but outside listed weeks
    one_week = _good_plan_dict(ride)
    one_week["weeks"] = [one_week["weeks"][0]]  # only week 1 listed; change on 2026-01-14 is in week 2
    probs = _check(1, one_week, package)
    assert any("does not fall within a week listed" in p for p in probs)

    # 9. Window extending past calendar.window(today)
    wide = _good_plan_dict(ride)
    wide["window"]["to"] = "2026-01-25"
    assert any("cannot end after" in p for p in _check(1, wide, package))


def test_refuses_invalid_workout_and_stores_nothing(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}

    # Non-ERG step shorter than 3 minutes fails calendar.check_workout via preview
    bad_wkt = _good_plan_dict(ride)
    bad_wkt["workouts"]["w1"]["items"][0]["duration_s"] = 60
    probs = _check(1, bad_wkt, package)
    assert any("Workout w1" in p for p in probs)
    assert _store.actions(1) == []

    # Structural failure (unknown intent) fails Pydantic validation
    bad_intent = _good_plan_dict(ride)
    bad_intent["workouts"]["w1"]["intent"] = "turbo_blast"
    assert _check(1, bad_intent, package) != []
    assert _store.actions(1) == []


def test_refuses_protected_stale_and_other_athlete_sessions(ride):  # noqa: F811
    wid = calendar.save_workout(1, None, _easy_workout("Own"), MONDAY, source="athlete")
    own_sid = calendar.schedule(1, wid, date(2026, 1, 8), MONDAY, source="athlete")
    past_sid = calendar.schedule(1, wid, date(2026, 1, 3), MONDAY, source="coach")
    matched_sid = calendar.schedule(1, wid, MONDAY, MONDAY, source="coach")
    calendar.match_by_hand(1, matched_sid, ride)
    removed_sid = calendar.schedule(1, wid, date(2026, 1, 9), MONDAY, source="coach")
    calendar.remove(1, removed_sid, MONDAY)

    # Second athlete's session
    athletes.save_profile(2, name="Other", time_zone="Europe/Madrid", sex="female")
    other_wid = calendar.save_workout(2, None, _easy_workout("Other"), MONDAY, source="coach")
    other_sid = calendar.schedule(2, other_wid, date(2026, 1, 10), MONDAY, source="coach")

    package = {"plan": _plan_part.plan_part(1, MONDAY)}

    # Unlisted athlete-placed session
    own_raw = _good_plan_dict(ride)
    own_raw["changes"].append({"kind": "move", "session_id": own_sid, "date": NEXT_MONDAY.isoformat()})
    assert any("needs a reason" in p for p in _check(1, own_raw, package))

    # Past session
    past_raw = _good_plan_dict(ride)
    past_raw["changes"].append({"kind": "remove", "session_id": past_sid})
    assert any("Past session" in p for p in _check(1, past_raw, package))

    # Matched session
    matched_raw = _good_plan_dict(ride)
    matched_raw["changes"].append({"kind": "remove", "session_id": matched_sid})
    assert any("matched to a ride" in p for p in _check(1, matched_raw, package))

    # Stale (replaced/removed) session
    stale_raw = _good_plan_dict(ride)
    stale_raw["changes"].append({"kind": "remove", "session_id": removed_sid})
    assert any("not a current session" in p for p in _check(1, stale_raw, package))

    # Other athlete's session
    other_raw = _good_plan_dict(ride)
    other_raw["changes"].append({"kind": "remove", "session_id": other_sid})
    assert any("not a current session" in p for p in _check(1, other_raw, package))
    assert WINDOW_END == date(2026, 1, 18)
