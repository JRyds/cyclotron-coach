"""Ports v1 tests/test_activity_store.py's device naming and event counts (annex E.19)."""

from cyclotron.analysis import _stored_fields as sf


def test_devices_by_garmins_name_and_role():
    found = sf.devices([
        {"device_index": 0, "manufacturer": 1, "garmin_product": 4440},
        {"device_index": 1, "manufacturer": 1, "antplus_device_type": 120, "product": None},
        {"device_index": 2, "manufacturer": 263, "antplus_device_type": 11, "favero_product": 12},
        {"device_index": 3, "manufacturer": 1},  # a built-in part with no role
    ])  # fmt: skip
    assert found[0]["role"] == "recording device"
    assert found[1] == {"name": "Garmin", "role": "heart rate"}
    assert found[2]["name"].startswith("Favero") and found[2]["role"] == "bike power"
    assert len(found) == 3


def test_unknown_maker_and_product_fall_back_to_words():
    assert sf.device_entry({"device_index": 0, "manufacturer": 89, "product": 7})["name"] == "Tacx model 7"
    assert sf._maker(None) == "Unknown Maker"


def test_gear_and_position_changes_are_counted():
    events = [{"event": 42}, {"event": 43}, {"event": 43}, {"event": 44}, {"event": 0}]
    assert sf.event_counts(events) == {"gears": 3, "positions": 1}


def test_garmin_zone_times_come_from_the_session_message():
    zones = [{"reference_mesg": 19, "time_in_hr_zone_s": [1]},
             {"reference_mesg": 18, "time_in_hr_zone_s": [10, 20], "hr_zone_high_boundary_bpm": [120, 150]}]  # fmt: skip
    assert sf.garmin_zone_times(zones) == {"time_in_hr_zone_s": [10, 20], "hr_zone_high_boundary_bpm": [120, 150]}
