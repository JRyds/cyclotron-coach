"""Milestone 3 slice 4 coach tests: hard-ride count (E1), atomic store_plan_card (E2), and decide/test cards (A)."""

from datetime import date

import pytest

from cyclotron.analysis import api as analysis
from cyclotron.coach import _plan, _plan_checks, _plan_part, _store
from cyclotron.coach.tests.test_coach import ride  # noqa: F401 - pytest fixture
from cyclotron.coach.tests.test_plan_slice3 import _good_plan_dict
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
    assert _plan_part.plan_part(1, MONDAY)["this_week_above_threshold_rides"] == 0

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
    assert _plan_part.plan_part(1, MONDAY)["this_week_above_threshold_rides"] == 1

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
    assert _plan_part.plan_part(1, MONDAY)["this_week_above_threshold_rides"] == 0

    # Power-less ride: 90 s HR above band counts; 20 s does not
    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [{"cycling": {"efforts": []}, "hr": {}, "bands": {"basis": "hr", "above_s": 90}}],
    )
    assert _plan_part.plan_part(1, MONDAY)["this_week_above_threshold_rides"] == 1

    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [{"cycling": {"efforts": []}, "hr": {}, "bands": {"basis": "hr", "above_s": 20}}],
    )
    assert _plan_part.plan_part(1, MONDAY)["this_week_above_threshold_rides"] == 0

    # Nothing stored -> None
    monkeypatch.setattr(analysis, "bundle", lambda aid, act_id: [])
    assert _plan_part.plan_part(1, MONDAY)["this_week_above_threshold_rides"] is None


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
