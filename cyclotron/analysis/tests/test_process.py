"""Processing stored activities end to end (annex E.3): made-up FIT files through activities into bundles."""

from datetime import date

import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import _store, api
from cyclotron.athletes import api as athletes
from cyclotron.health import api as health
from cyclotron.platform import api as platform
from tests import fit_samples

DAY = date(2026, 1, 5)


@pytest.fixture
def add():
    def _add(sample: bytes, gid: str = "1") -> int:
        rel = f"fit/1/{gid}.fit"
        path = platform.data_path() / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(sample)
        return activities.add_from_fit(1, gid, rel, {})

    return _add


@pytest.fixture
def athlete():
    athletes.save_profile(1, name="Test", time_zone="Europe/Madrid", sex="male")
    athletes.add_value(1, "ftp", 200, "onboarding", DAY)
    athletes.add_value(1, "max_hr", 186, "onboarding", DAY)


def test_ride_gets_a_bundle_with_values_used(add, athlete):
    aid = add(fit_samples.ride())
    assert api.process(1, aid)
    (b,) = api.bundle(1, aid)
    assert b["values_used"]["ftp"] == 200 and b["processing_version"] == api.PROCESSING_VERSION
    assert b["cycling"]["np_w"] and b["cycling"]["power_zones"] and b["error"] is None
    assert b["hr"]["trimp"] is None and b["waiting"] == {"trimp": "resting_hr"}  # waiting, never zero
    assert api.best_efforts(1, 60, DAY, DAY)[0]["watts"] > 0


def test_trimp_fills_once_three_resting_readings_exist(add, athlete):
    for d in (3, 4, 5):
        health.save_day(1, date(2026, 1, d), {"summary": {"restingHeartRate": 50}})
    aid = add(fit_samples.ride())
    api.process(1, aid)
    (b,) = api.bundle(1, aid)
    assert b["hr"]["trimp"] is not None and b["hr"]["resting_hr_used_bpm"] == 50 and b["waiting"] == {}


def test_hilly_ride_has_climbs_and_sections(add, athlete):
    aid = add(fit_samples.hilly_ride())
    api.process(1, aid)
    (b,) = api.bundle(1, aid)
    assert b["cycling"]["climbs"] and b["cycling"]["climbs"][0]["source"] == "ClimbPro"
    assert b["sections"]["sections"]


def test_workout_is_scored(add, athlete):
    aid = add(fit_samples.workout_ride())
    api.process(1, aid)
    assert api.bundle(1, aid)[0]["execution"]["mode"] == "scored"


def test_multisport_is_worked_out_per_session(add, athlete):
    aid = add(fit_samples.multisport())
    api.process(1, aid)
    found = api.bundle(1, aid)
    assert len(found) == activities.get(1, aid)["sessions"]


def test_a_bad_activity_stores_the_error_and_keeps_going(add, athlete, monkeypatch):
    aid = add(fit_samples.ride())
    monkeypatch.setattr("cyclotron.analysis._process.load", lambda *a: 1 / 0)
    assert api.process(1, aid) is False
    assert "ZeroDivisionError" in api.bundle(1, aid)[0]["error"]


def test_a_new_ftp_in_the_past_reprocesses_from_its_day(add, athlete):
    aid = add(fit_samples.ride())
    api.process(1, aid)
    athletes.add_value(1, "ftp", 250, "manual", DAY)
    assert api.reprocess_from(1, DAY) == 1
    assert api.bundle(1, aid)[0]["values_used"]["ftp"] == 250


def test_cp_from_rides_needs_all_three_durations(add, athlete):
    for seconds, watts in ((180, 400), (420, 330), (720, 300)):
        with platform.connect() as conn:
            conn.execute("INSERT INTO analysis_best_efforts VALUES (9, 1, 0, '2026-01-01', ?, 0, ?, NULL, NULL, NULL)",
                         (seconds, watts))  # fmt: skip
    found = api.cp_from_rides(1, DAY)
    assert found["cp"] > 0 and [p["duration_s"] for p in found["points"]] == [180, 420, 720]
    assert _store.cp_from_rides(1, date(2026, 1, 1)) is None  # the day's own rides don't count


def test_cp_from_rides_excludes_hidden_activities(add, athlete):
    aid = add(fit_samples.ride())
    ride_day = activities.get(1, aid)["local_date"]
    with platform.connect() as conn:
        for seconds, watts in ((180, 410), (420, 340), (720, 310)):
            conn.execute(
                "INSERT INTO analysis_best_efforts VALUES (?, 1, 0, ?, ?, 0, ?, NULL, NULL, NULL)",
                (aid, ride_day, seconds, watts),
            )
    as_of = date(2026, 1, 6)
    assert api.cp_from_rides(1, as_of) is not None
    activities.hide(1, aid, hidden=True)
    assert api.cp_from_rides(1, as_of) is None


def test_an_older_processing_version_is_worked_out_again(add, athlete):
    aid = add(fit_samples.ride())
    api.process(1, aid)
    with platform.connect() as conn:
        conn.execute("UPDATE analysis_bundles SET processing_version = 1")
    assert api.reprocess_from(1, None) == 1
    assert api.bundle(1, aid)[0]["processing_version"] == api.PROCESSING_VERSION


def test_catch_up_redoes_only_older_versions(add, athlete):
    aid = add(fit_samples.ride())
    api.process(1, aid)
    assert api.catch_up(1) is None
    with platform.connect() as conn:
        conn.execute("UPDATE analysis_bundles SET processing_version = 1 WHERE activity_id = ?", (aid,))
    assert api.catch_up(1) is not None
    assert api.bundle(1, aid)[0]["processing_version"] == api.PROCESSING_VERSION
    events = [e for e in platform.recent(1) if e["kind"] == "processing"]
    assert len(events) == 1
    assert f"processing version {api.PROCESSING_VERSION}" in events[0]["text"]
    assert api.catch_up(1) is None
    assert len([e for e in platform.recent(1) if e["kind"] == "processing"]) == 1
