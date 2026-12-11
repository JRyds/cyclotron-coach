"""Ports v1 tests/test_progress.py::test_data_profile_records_coverage_and_page (annex E.12) to plain ride dicts,
plus a stored profile from a processed made-up ride."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.dataprofile import _parts, _rides, api
from cyclotron.platform import api as platform
from tests import fit_samples

TODAY = date(2026, 12, 10)


def _ride(day=TODAY, intent=None, kind="endurance", **cycling):
    best = {300: {"watts": 125, "start_s": 600}, 1200: {"watts": 101, "start_s": 0},
            3600: {"watts": 85, "start_s": 0}}  # fmt: skip
    return {"id": 1, "day": day, "sport": "cycling", "indoor": False, "duration_s": 3700, "load": 50, "intent": intent,
            "kind": kind, "session": {"avg_heart_rate_bpm": 130}, "best": best,
            "efforts": [{"kind": "vo2max", "start_s": 590, "duration_s": 320}],
            "cycling": {"suggested_tag": "endurance", "efficiency_factor": 0.74, "hr_drift_pct": 2.1, "np_w": 90,
                        "intensity_factor": 0.456, **cycling}}  # fmt: skip


def test_records_coverage_and_typical_rides():
    rides = [_ride()]
    best = _parts.records(rides, TODAY)
    assert best["all"]["300"]["watts"] == 125 and best["6w"]["1200"]["watts"] == 101
    cover = {c["seconds"]: c for c in _parts.coverage(rides, best)}
    assert cover[300]["real_effort"] and not cover[1200]["real_effort"] and cover[1200]["note"]
    assert cover[5]["note"] == "nothing on record"
    typical = _parts.typical(rides, TODAY, {"endurance": "Steady"})
    assert typical[0]["kind_name"] == "Steady" and typical[0]["if"] == 0.46
    steady = _parts.aerobic(rides, TODAY, None, [])  # the data decides, whatever the athlete said (JP 11 Dec)
    assert (steady["endurance_rides_6w"], steady["ef_6w"], steady["drift_6w"], steady["ef_6w_n"]) == (1, 0.74, 2.1, 1)
    assert _parts.aerobic([_ride(intent="steady", kind="threshold")], TODAY, None, [])["endurance_rides_6w"] == 0


def test_windows_and_the_earliest_ride_wins_a_tie():
    old, new = _ride(TODAY - timedelta(days=90)), _ride(TODAY - timedelta(days=89))
    old["id"], new["id"] = 1, 2
    best = _parts.records([old, new], TODAY)
    assert best["all"]["300"]["activity_id"] == 1 and best["90d"]["300"]["activity_id"] == 2
    assert best["6w"]["300"] is None


def test_a_test_label_and_long_rides_count_as_real_efforts():
    ride = _ride(intent="test_20min")
    assert _parts.real_effort(ride, 1200) and not _parts.real_effort(_ride(), 7200)
    cp = _ride(intent="test_cp")
    cp["best"][420] = {"watts": 150, "start_s": 0}
    assert _parts.real_effort(cp, 420) and not _parts.real_effort(_ride(), 420)


def test_lr_balance_reads_garmins_bits():
    assert _rides.lr_balance(0x8000 | 5100) == {"left": 49.0, "right": 51.0}
    assert _rides.lr_balance(4900) == {"left": 49.0, "right": 51.0}


def test_profile_is_stored_per_day_from_processed_rides():
    athletes.save_profile(1, name="Test", time_zone="Europe/Madrid", sex="male")
    athletes.add_value(1, "ftp", 200, "onboarding", date(2026, 1, 5))
    path = platform.data_path() / "fit/1/1.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    analysis.process(1, activities.add_from_fit(1, "1", "fit/1/1.fit", {}))
    day = date(2026, 1, 5)
    found = api.as_of(1, day)
    assert found["records"]["all"]["60"]["date"] == day.isoformat() and found["capacity"]["ftp"]["value"] == 200
    assert api.get(1, day) == found
    assert api.as_of(1, date(2026, 1, 4))["records"]["all"]["60"] is None  # a later ride never leaks back
