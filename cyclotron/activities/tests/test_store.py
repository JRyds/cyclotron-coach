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
    api.set_input(1, aid, label="endurance", notes=" windy ")
    assert add(fit_samples.ride()) == aid
    assert len(api.list(1)) == 1
    assert api.get_input(1, aid)["label"] == "endurance" and api.get_input(1, aid)["notes"] == "windy"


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
    assert api.answer_check(1, aid, "keep") is False  # no label yet
    api.set_input(1, aid, label="threshold")
    assert api.answer_check(1, aid, "keep") and api.get_input(1, aid)["kept_label"] == "threshold"
    assert api.answer_check(1, aid, "off_day") and api.get_input(1, aid)["off_day"] == 1
    assert api.answer_check(1, aid, "bogus") is False


def test_food_in_kj_uses_garmins_factor():
    assert api.food_kj(100) == pytest.approx(419.0) and api.food_kj(None) is None
