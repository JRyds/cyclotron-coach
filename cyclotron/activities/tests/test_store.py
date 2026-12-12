"""Activity storage and the athlete's input (D3 section 2; v1 activity_log rules). Made-up FIT files only."""

import pytest

from cyclotron.activities import api
from cyclotron.platform import api as platform
from tests import fit_samples


@pytest.fixture
def add():
    def _add(sample: bytes, gid: str = "1", athlete_id: int = 1, summary: dict | None = None) -> int | None:
        rel = f"fit/{athlete_id}/{gid}.fit"
        path = platform.data_path() / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(sample)
        return api.add_from_fit(athlete_id, gid, rel, summary or {"activityName": "Test", "movingDuration": 1100})

    return _add


def test_ride_is_stored_with_parts_and_streams(add):
    aid = add(fit_samples.ride())
    item = api.get(1, aid)
    assert (item["sport"], item["sub_sport"], item["indoor"]) == ("cycling", "road", 0)
    assert item["timer_s"] == 1200.0 and item["distance_m"] == 9600.0 and item["moving_s"] == 1100
    assert item["start_utc"] == "2026-01-05T18:00:00Z" and item["sessions"] == 1
    s = api.streams(1, aid)
    assert "power_w" in s and len(s["power_w"]) == len(s["utc"])
    assert item["parts"][0]["session_json"]["avg_power_w"] == 150


def test_reading_again_keeps_one_row_and_the_input(add):
    aid = add(fit_samples.ride())
    api.set_input(1, aid, label="steady", notes=" windy ")
    assert add(fit_samples.ride()) == aid
    assert len(api.list(1)) == 1
    assert api.get_input(1, aid)["label"] == "steady" and api.get_input(1, aid)["notes"] == "windy"


def test_multisport_and_indoor(add):
    multi = add(fit_samples.multisport(), "2")
    indoor = add(fit_samples.run(), "3")
    assert api.get(1, multi)["sport"] == "multisport" and api.get(1, multi)["sessions"] > 1
    assert api.get(1, indoor)["indoor"] is None  # indoor is only said for rides


def test_file_without_session_is_not_stored(add):
    assert add(fit_samples.course_file(), "4") is None
    assert api.list(1) == []


def test_other_athlete_cannot_see_or_change(add):
    aid = add(fit_samples.ride())
    assert api.get(2, aid) is None and api.streams(2, aid) == {}
    with pytest.raises(LookupError):
        api.set_input(2, aid, notes="x")


def test_hide_and_list(add):
    aid = add(fit_samples.ride())
    api.hide(1, aid)
    assert api.list(1) == [] and len(api.list(1, hidden=True)) == 1


def test_typed_effort_never_replaces_the_device(add):
    aid = add(fit_samples.ride())
    from cyclotron.activities import _input

    _input.set_device_effort(1, aid, 6, 75)
    api.set_input(1, aid, rpe=9, feel=25)
    got = api.get_input(1, aid)
    assert (got["rpe"], got["rpe_source"], got["feel"], got["feel_source"]) == (6, "device", 75, "device")


def test_input_rejects_unknown_values(add):
    aid = add(fit_samples.ride())
    with pytest.raises(ValueError):
        api.set_input(1, aid, label="made_up")
    with pytest.raises(ValueError):
        api.set_input(1, aid, feel=30)


def test_check_answers(add):
    aid = add(fit_samples.ride())
    assert not api.get_input(1, aid).get("check_answered")
    api.answer_check(1, aid, "  ")  # a blank answer still answers
    assert api.get_input(1, aid)["check_answered"] == 1 and api.get_input(1, aid)["check_note"] is None
    api.answer_check(1, aid, "x" * 600)
    assert len(api.get_input(1, aid)["check_note"]) == api.CHECK_NOTE_MAX
    with pytest.raises(LookupError):
        api.answer_check(2, aid, "not mine")


def test_every_intent_and_test_is_accepted(add):
    aid = add(fit_samples.ride())
    for key in api.LABELS:
        api.set_input(1, aid, label=key)
    assert api.get_input(1, aid)["label"] == "test_progression" and len(api.TESTS) == 6


def test_food_in_kj_uses_garmins_factor():
    assert api.food_kj(100) == pytest.approx(419.0) and api.food_kj(None) is None


def test_old_labels_move_to_what_you_set_out_to_do():
    """Migration 0002 on a 2.0.1 database: labels mapped, off days and kept labels answer the check (JP 11 Dec)."""
    import sqlite3
    from pathlib import Path

    folder = Path(api.__file__).parent / "migrations"
    conn = sqlite3.connect(":memory:")
    conn.executescript((folder / "0001_activities.sql").read_text())
    for n, label, off in [
        (1, "endurance", 0),
        (2, "threshold", 1),
        (3, "commute", 0),
        (4, "test_20min", 0),
        (5, None, 0),
    ]:
        conn.execute("INSERT INTO activities_items (id, athlete_id, garmin_activity_id, fit_path, fit_reader_version, "
                     "sport, start_utc, start_local, local_date, sessions, added_utc) "
                     "VALUES (?, 1, ?, 'f', 1, 'cycling', 't', 't', 'd', 1, 't')", (n, str(n)))  # fmt: skip
        conn.execute("INSERT INTO activities_input (activity_id, athlete_id, label, off_day, updated_utc) "
                     "VALUES (?, 1, ?, ?, 't')", (n, label, off))  # fmt: skip
    conn.execute("INSERT INTO activities_keep_label VALUES (3, 1, 'commute')")
    conn.executescript((folder / "0002_intent.sql").read_text())
    rows = conn.execute("SELECT activity_id, label, check_answered FROM activities_input ORDER BY 1").fetchall()
    assert rows == [(1, "steady", 0), (2, "hard", 1), (3, "unstructured", 1), (4, "test_20min", 0), (5, None, 0)]
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'activities_keep_label'").fetchone()
