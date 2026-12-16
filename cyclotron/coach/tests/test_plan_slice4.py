"""Milestone 3 slice 4 coach tests: hard-ride count (E1), atomic store_plan_card (E2), and decide/test cards (A)."""

from datetime import date

from cyclotron.analysis import api as analysis
from cyclotron.coach import _plan_part
from cyclotron.coach.tests.test_coach import ride  # noqa: F401 - pytest fixture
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
