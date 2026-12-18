"""Integration tests for curated workout archetypes inside coach plan cards (Slice 3)."""

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _plan, _plan_checks, _plan_part
from cyclotron.coach.tests.test_coach import DAY, ride  # noqa: F401 - pytest fixtures
from cyclotron.coach.tests.test_plan_slice3 import MONDAY, _good_plan_dict


def test_plan_part_exposes_erg_filtered_archetypes(ride):  # noqa: F811
    part_off = _plan_part.plan_part(1, MONDAY)
    keys_off = {a["key"] for a in part_off["archetypes"]}
    assert "sweet_spot" in keys_off and "vo2_short_30_15" not in keys_off

    athletes.set_ride_setting(1, "erg", 1, MONDAY)
    part_on = _plan_part.plan_part(1, MONDAY)
    keys_on = {a["key"] for a in part_on["archetypes"]}
    assert "vo2_short_30_15" in keys_on


def test_plan_with_archetype_compiles_validates_and_accepts(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}
    known = _checks.paths(package)
    plan_dict = _good_plan_dict(ride)
    plan_dict["workouts"] = {"w1": {"archetype": "sweet_spot", "level": 2, "minutes": 60, "notes": "Steady cadence."}}
    plan_dict["weeks"] = [plan_dict["weeks"][1]]
    plan_dict["changes"] = [{"kind": "add", "date": "2026-01-14", "workout": "w1"}]

    parsed, problems = _plan_checks.check_plan(1, plan_dict, package, known, DAY)
    assert problems == []
    assert parsed is not None
    assert parsed.workouts["w1"].name == "Sweet Spot Intervals (3x12 min)"
    assert parsed.workouts["w1"].notes == "Steady cadence."

    # Compiled plan accepts onto the Calendar cleanly
    cal_plan, _ = _plan.to_calendar_plan(parsed)
    calendar.accept(1, cal_plan, DAY, 1, calendar.latest_change_id(1))
    sess = calendar.sessions(1, MONDAY, MONDAY.replace(day=25), DAY)
    assert any(s.name == "Sweet Spot Intervals (3x12 min)" for s in sess)


def test_plan_refuses_erg_only_archetype_when_erg_off_and_rejects_extra_keys(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}
    known = _checks.paths(package)
    plan_dict = _good_plan_dict(ride)
    plan_dict["workouts"] = {"w1": {"archetype": "vo2_short_30_15", "level": 1}}
    _, probs = _plan_checks.check_plan(1, plan_dict, package, known, DAY)
    assert any("requires ERG mode" in p for p in probs)

    plan_dict["workouts"] = {"w1": {"archetype": "sweet_spot", "level": 1, "bogus": 123}}
    _, probs2 = _plan_checks.check_plan(1, plan_dict, package, known, DAY)
    assert any("unexpected fields" in p for p in probs2)
