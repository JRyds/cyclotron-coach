"""Integration tests for curated workout archetypes inside coach plan cards (Slice 3)."""

import json

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _flow, _package, _plan, _plan_checks, _plan_part, _schema, _store, api
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures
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


def test_plan_chat_end_to_end_with_archetypes_saves_and_accepts(fake, ride, monkeypatch):  # noqa: F811
    """Full api.chat(..., kind='plan') -> _checks.reply -> save_action -> open_plan -> decide pipeline."""
    monkeypatch.setattr(_package, "today", lambda _aid: MONDAY)

    plan_dict = _good_plan_dict(ride)
    plan_dict["workouts"] = {
        "w1": {"archetype": "recovery_spin", "level": 1, "minutes": 30},
        "w2": {"archetype": "endurance", "level": 1, "minutes": 45},
    }
    plan_dict["changes"] = [
        {"kind": "add", "date": "2026-01-07", "workout": "w1"},
        {"kind": "add", "date": "2026-01-14", "workout": "w2"},
    ]
    action = _schema.Action(
        kind="plan",
        summary="Two easy weeks with curated archetypes.",
        reason="Starts gently after Monday's ride.",
        content=json.dumps(plan_dict),
    )
    fake.replies = [
        _schema.Reply(
            text="Here is a gentle two-week plan to restart.",
            figures=["plan.rides.0.load.tss"],
            action=action,
        )
    ]

    thread_id = api.chat(1, "Send my next two weeks of rides.", kind="plan")
    assert thread_id > 0

    card = api.open_plan(1)
    assert card is not None
    stored_workouts = card["proposal"]["content"]["plan"]["workouts"]
    assert stored_workouts["w1"]["name"] == "Easy Recovery Spin (30 min)"
    assert stored_workouts["w2"]["name"] == "Steady Endurance (45 min)"
    assert all("archetype" not in w and "items" in w for w in stored_workouts.values())

    assert api.decide(1, card["id"], True) is True
    sess = calendar.sessions(1, MONDAY, MONDAY.replace(day=25), MONDAY)
    names = {s.name for s in sess}
    assert {"Easy Recovery Spin (30 min)", "Steady Endurance (45 min)"} <= names


def test_save_action_expands_unexpanded_archetype_plan_directly(ride, monkeypatch):  # noqa: F811
    """Even a direct save_action() call with unexpanded archetype specs expands via the single parse_plan path."""
    monkeypatch.setattr(_package, "today", lambda _aid: MONDAY)
    plan_dict = _good_plan_dict(ride)
    plan_dict["workouts"] = {"w1": {"archetype": "sweet_spot", "level": 1, "minutes": 45}}
    plan_dict["weeks"] = [plan_dict["weeks"][1]]
    plan_dict["changes"] = [{"kind": "add", "date": "2026-01-14", "workout": "w1"}]

    thread_id = _store.new_thread(1, "plan")
    msg_id = _store.add_message(1, thread_id, "coach", "chat", "Direct save")
    action = _schema.Action(
        kind="plan", summary="One sweet spot ride", reason="Steady progression.", content=json.dumps(plan_dict)
    )
    action_id = _flow.save_action(1, msg_id, action)
    assert action_id > 0
    card = api.open_plan(1)
    assert card is not None and card["id"] == action_id
    assert card["proposal"]["content"]["plan"]["workouts"]["w1"]["name"] == "Sweet Spot Intervals (3x10 min)"


def test_fri_sun_check_plan_allows_three_iso_weeks_while_monday_refuses(ride):  # noqa: F811
    from datetime import date

    friday = date(2026, 1, 9)
    package = {"plan": _plan_part.plan_part(1, friday)}
    known = _checks.paths(package)
    plan_dict = _good_plan_dict(ride)
    plan_dict["window"] = {"from": "2026-01-09", "to": "2026-01-25"}
    plan_dict["weeks"].append(
        {
            "start": "2026-01-19",
            "reason": "Continue steady volume in the second full week.",
            "basis": {"ride": ride},
            "figures": ["plan.rides.0.load.tss"],
        }
    )
    plan_dict["workouts"] = {"w1": {"archetype": "recovery_spin", "level": 1, "minutes": 20}}
    plan_dict["changes"] = [
        {"kind": "add", "date": "2026-01-10", "workout": "w1"},
        {"kind": "add", "date": "2026-01-14", "workout": "w1"},
        {"kind": "add", "date": "2026-01-21", "workout": "w1"},
    ]
    parsed, probs = _plan_checks.check_plan(1, plan_dict, package, known, friday)
    assert probs == [] and parsed is not None

    # On a Monday, 3 weeks is still refused
    mon_pkg = {"plan": _plan_part.plan_part(1, MONDAY)}
    _, mon_probs = _plan_checks.check_plan(1, plan_dict, mon_pkg, _checks.paths(mon_pkg), MONDAY)
    assert any("at most 2 weeks" in p for p in mon_probs)
