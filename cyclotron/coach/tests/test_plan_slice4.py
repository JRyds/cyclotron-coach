"""Milestone 3 slice 4 coach tests: hard-ride count (E1), atomic store_plan_card (E2), and decide/test cards (A)."""

import json
from datetime import date, timedelta

import pytest

from cyclotron.analysis import api as analysis
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _package, _plan, _plan_checks, _plan_part, _schema, _store, api as coach
from cyclotron.coach.tests.test_coach import ride  # noqa: F401 - pytest fixture
from cyclotron.coach.tests.test_plan_slice3 import _easy_workout, _good_plan_dict
from cyclotron.science import api as science

MONDAY = date(2026, 1, 5)


def test_above_threshold_count_power_spike_vs_intervals_and_hr_fallback(ride, monkeypatch):  # noqa: F811
    ftp = 250
    # 2-hour easy ride (150 W) with a single 1-second spike over 105% FTP (280 W) -> 0 efforts, does NOT count
    easy_power = [150.0] * 7200
    easy_power[1000] = 280.0
    easy_efforts = science.efforts(easy_power, [130] * 7200, ftp)
    assert easy_efforts == []

    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [
            {
                "cycling": {"efforts": easy_efforts, "ftp_used_w": ftp, "np_w": 150},
                "hr": {},
                "bands": {"basis": "power", "low_s": 7199, "high_s": 0, "above_s": 1},
            }
        ],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] == 0

    # Ride with 3 x 3 min at 110% FTP (275 W) separated by 3 min easy -> 3 vo2max efforts, DOES count
    interval_power = [150.0] * 300
    for _ in range(3):
        interval_power.extend([275.0] * 180)
        interval_power.extend([140.0] * 180)
    interval_efforts = science.efforts(interval_power, [160] * len(interval_power), ftp)
    assert any(e["kind"] == "vo2max" for e in interval_efforts)

    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [
            {
                "cycling": {"efforts": interval_efforts, "ftp_used_w": ftp, "np_w": 210},
                "hr": {},
                "bands": {"basis": "power", "low_s": 840, "high_s": 0, "above_s": 540},
            }
        ],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] == 1

    # Sprints alone do not count
    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [
            {
                "cycling": {"efforts": [{"kind": "sprint", "duration_s": 10}], "ftp_used_w": ftp, "np_w": 180},
                "hr": {},
                "bands": {"basis": "power", "low_s": 3590, "high_s": 0, "above_s": 10},
            }
        ],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] == 0

    # Power-less ride: 90 s HR above band counts; 20 s does not
    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [{"cycling": {"efforts": []}, "hr": {}, "bands": {"basis": "hr", "above_s": 90}}],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] == 1

    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [{"cycling": {"efforts": []}, "hr": {}, "bands": {"basis": "hr", "above_s": 20}}],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] == 0

    # Nothing stored -> None
    monkeypatch.setattr(analysis, "bundle", lambda aid, act_id: [])
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] is None


def test_store_plan_card_is_atomic_when_supersede_fails(ride, monkeypatch):  # noqa: F811
    coach_plan = _plan.CoachPlan.model_validate(_good_plan_dict(ride))
    tid = _store.new_thread(1, "plan")
    m1 = _store.add_message(1, tid, "coach", "reply", "First plan")
    a1 = _plan_checks.store_plan_card(1, m1, "First plan", "Reason 1.", coach_plan)

    m2 = _store.add_message(1, tid, "coach", "reply", "Second plan")

    def boom(*args, **kwargs):
        raise RuntimeError("supersede failed")

    with monkeypatch.context() as mp:
        mp.setattr(_store, "supersede_open", boom)
        with pytest.raises(RuntimeError, match="supersede failed"):
            _plan_checks.store_plan_card(1, m2, "Second plan", "Reason 2.", coach_plan)

    # New card rolled back; first card remains the single open plan card
    all_actions = _store.actions(1)
    assert [(a["id"], a["status"]) for a in all_actions] == [(a1, "open")]

    # Normal case leaves exactly one open plan card
    a2 = _plan_checks.store_plan_card(1, m2, "Second plan", "Reason 2.", coach_plan)
    open_now = _store.open_actions(1, "plan")
    assert [a["id"] for a in open_now] == [a2]
    statuses = {a["id"]: a["status"] for a in _store.actions(1)}
    assert statuses == {a1: "superseded", a2: "open"}


def _seed_plan(ride_id: int) -> int:
    coach_plan = _plan.CoachPlan.model_validate(_good_plan_dict(ride_id))
    tid = _store.new_thread(1, "plan")
    mid = _store.add_message(1, tid, "coach", "reply", "Here is your plan.")
    return _plan_checks.store_plan_card(1, mid, "Two easy weeks", "Based on Monday's ride.", coach_plan)


def test_decide_plan_accept_decline_and_isolation(ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda aid: MONDAY)
    a1 = _seed_plan(ride)

    # Another athlete cannot accept or see this card
    assert coach.decide(2, a1, accept=True) is False
    assert calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY) == []

    # Decline changes nothing and marks declined
    assert coach.decide(1, a1, accept=False) is True
    assert calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY) == []
    assert _store.actions(1)[0]["status"] == "declined"

    # Accept applies sessions with coach_card + action id, marks accepted; second accept is a no-op
    a2 = _seed_plan(ride)
    assert coach.decide(1, a2, accept=True) is True
    sessions = calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY)
    assert len(sessions) == 2
    assert all(s.source == "coach" for s in sessions)
    changes = calendar.changes(1)
    assert len(changes) == 2
    assert all(c["via"] == "coach_card" and c["coach_action_id"] == a2 for c in changes)
    assert {a["id"]: a["status"] for a in _store.actions(1)}[a2] == "accepted"

    assert coach.decide(1, a2, accept=True) is False
    assert len(calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY)) == 2


def test_decide_plan_stale_refused_and_crash_after_accept(ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda aid: MONDAY)

    # Stale: external calendar change after card stored
    a_stale = _seed_plan(ride)
    wid = calendar.save_workout(1, None, _easy_workout("Rider Spin"), MONDAY, source="athlete")
    calendar.schedule(1, wid, date(2026, 1, 6), MONDAY, source="athlete")
    with pytest.raises(
        coach.CoachError, match=r"^Your calendar changed since the coach wrote this\. Ask the coach again\.$"
    ):
        coach.decide(1, a_stale, accept=True)
    assert {a["id"]: a["status"] for a in _store.actions(1)}[a_stale] == "superseded"
    assert len(calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY)) == 1  # only the rider's own session

    # Refused: today moved past plan window start
    a_old = _seed_plan(ride)
    monkeypatch.setattr(_package, "today", lambda aid: MONDAY + timedelta(days=3))
    with pytest.raises(coach.CoachError, match=r"Ask the coach again\.$"):
        coach.decide(1, a_old, accept=True)
    assert {a["id"]: a["status"] for a in _store.actions(1)}[a_old] == "superseded"

    # Crash after calendar.accept succeeds: marking card fails, second decide hits stale and does not double-apply
    monkeypatch.setattr(_package, "today", lambda aid: MONDAY)
    a_crash = _seed_plan(ride)
    before_count = len(calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY))
    with monkeypatch.context() as mp:
        mp.setattr(_store, "decide", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("db hiccup")))
        with pytest.raises(RuntimeError, match="db hiccup"):
            coach.decide(1, a_crash, accept=True)
    after_first = len(calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY))
    assert after_first == before_count + 2
    assert {a["id"]: a["status"] for a in _store.actions(1)}[a_crash] == "open"

    with pytest.raises(coach.CoachError, match=r"Your calendar changed since the coach wrote this"):
        coach.decide(1, a_crash, accept=True)
    assert len(calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY)) == after_first
    assert {a["id"]: a["status"] for a in _store.actions(1)}[a_crash] == "superseded"


def test_dated_and_undated_test_cards_and_checks(ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda aid: MONDAY)
    test_workout = {
        "name": "20-Min FTP Test",
        "intent": "test_20min",
        "items": [
            {
                "item": "step",
                "type": "active",
                "duration_kind": "time",
                "duration_s": 1200,
                "target": {"kind": "open"},
            }
        ],
    }

    # _checks.action validates dated test cards using calendar.preview
    good_action = _schema.Action(
        kind="test",
        summary="Schedule 20-min FTP test",
        reason="Signs suggest a fresh FTP.",
        content=json.dumps(
            {"test": "20min", "how": "Warm up, then 20 min all out.", "date": "2026-01-08", "workout": test_workout}
        ),
    )
    assert _checks.action(good_action, athlete_id=1, today=MONDAY) == []

    half_action = _schema.Action(
        kind="test",
        summary="Incomplete",
        reason="Missing workout.",
        content=json.dumps({"test": "20min", "how": "Go hard.", "date": "2026-01-08"}),
    )
    assert _checks.action(half_action, athlete_id=1, today=MONDAY)

    past_action = _schema.Action(
        kind="test",
        summary="Past date",
        reason="Invalid.",
        content=json.dumps({"test": "20min", "how": "Go hard.", "date": "2026-01-01", "workout": test_workout}),
    )
    assert _checks.action(past_action, athlete_id=1, today=MONDAY)

    # Accept dated test card -> lands on calendar as coach workout
    tid = _store.new_thread(1, "general")
    mid = _store.add_message(1, tid, "coach", "chat", "Let's test.")
    a_dated = _store.add_action(1, mid, "test", good_action.model_dump())
    assert coach.decide(1, a_dated, accept=True) is True
    sessions = calendar.sessions(1, date(2026, 1, 8), date(2026, 1, 8), MONDAY)
    assert len(sessions) == 1
    assert sessions[0].name == "20-Min FTP Test" and sessions[0].source == "coach"

    # Accept undated test card -> unchanged (no calendar session added)
    undated = _schema.Action(
        kind="test",
        summary="Do a ramp test",
        reason="Manual test.",
        content=json.dumps({"test": "ramp", "how": "1 min steps until failure."}),
    )
    a_undated = _store.add_action(1, mid, "test", undated.model_dump())
    assert coach.decide(1, a_undated, accept=True) is True
    assert len(calendar.sessions(1, MONDAY, date(2026, 1, 18), MONDAY)) == 1
