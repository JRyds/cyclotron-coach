"""Ports v1 tests/test_fit_tables.py to plain data (annex C.1, E.2). Files are made up with Garmin's own
encoder (tests/fit_samples.py); no real person's data."""

import pytest

from cyclotron.fit import _read, api
from tests import fit_samples


@pytest.fixture
def read(tmp_path):
    def _read_sample(sample: bytes):
        path = tmp_path / "a.fit"
        path.write_bytes(sample)
        return api.read(path)

    return _read_sample


def test_ride_figures_are_read_as_garmin_gives_them(read):
    a = read(fit_samples.ride())
    s = a.sessions[0].session
    assert (s["sport"], s["sub_sport"]) == (2, 7)
    assert s["total_timer_time_s"] == 1200.0 and s["total_distance_m"] == 9600.0
    assert (s["avg_power_w"], s["normalized_power_w"], s["avg_heart_rate_bpm"]) == (150, 152, 120)
    assert s["start_time_utc"] == "2026-01-05T18:00:00Z"
    assert s["left_right_balance"] == 0x8000 | 5100  # bit fields stay the number Garmin wrote
    assert s["avg_cadence"] == 88 and s.get("avg_running_cadence_strides_per_min") is None
    assert a.file_parts["activity"][0]["local_timestamp_local"] == "2026-01-05T19:20:00"
    record = a.sessions[0].records[5]
    assert record["power_w"] == 150 and record["heart_rate_bpm"] == 120 and record["utc"] == 1767636005


def test_every_message_belongs_to_its_session_and_multisport_keeps_each(read):
    a = read(fit_samples.multisport())
    assert [s.session["sport"] for s in a.sessions] == [1, 2]
    assert [len(s.records) for s in a.sessions] == [120, 120]
    assert [s.parts["lap"][0]["sport"] for s in a.sessions] == [1, 2]


def test_smart_recorded_walk_keeps_real_times_and_pauses(read):
    s = read(fit_samples.walk_with_pause()).sessions[0]
    assert len(s.records) == 100
    assert s.records[49]["timestamp_utc"] == "2026-01-05T18:04:54Z"
    assert s.records[50]["timestamp_utc"] == "2026-01-05T18:07:00Z"
    assert [kind for _, kind in s.timer_events()] == [0, 1, 0, 4]  # start, stop, start, stop_all
    assert (s.session["total_timer_time_s"], s.session["total_elapsed_time_s"]) == (600.0, 720.0)


def test_strength_sets(read):
    s = read(fit_samples.strength()).sessions[0]
    sets = [(x["set_type"], x.get("repetitions"), x.get("weight_kg")) for x in s.parts["set"]]
    assert sets == [(1, 10, 20.0), (0, None, None), (1, 8, 22.5)]
    assert s.session["total_reps"] == 18


def test_workout_and_steps(read):
    a = read(fit_samples.workout_ride())
    steps = a.file_parts["workout_step"]
    assert (steps[0]["duration_type"], steps[0]["duration_time_s"]) == (0, 300.0)
    assert (steps[0]["custom_target_power_low"], steps[0]["custom_target_power_high"]) == (1100, 1150)
    assert steps[0]["notes"] == "Easy spin" and steps[1]["custom_target_power_low"] == 95
    assert [lap["wkt_step_index"] for lap in a.sessions[0].parts["lap"]] == [0, 1]
    assert a.file_parts["workout"][0]["wkt_name"] == "Made-up ramp"


def test_a_file_cut_short_gets_a_session_built_from_its_records(read):
    a = read(fit_samples.cut_short())
    s = a.sessions[0].session
    assert (s["start_time_utc"], s["timestamp_utc"]) == ("2026-01-05T18:01:40Z", "2026-01-05T18:06:39Z")
    assert a.session_built and len(a.sessions[0].records) == 300


def test_codes_the_profile_doesnt_name_are_kept(read):
    assert read(fit_samples.unnamed_sport_code()).sessions[0].session["sport"] == 200


def test_a_file_that_isnt_an_activity_is_noted_not_read(read):
    a = read(fit_samples.course_file())
    assert not a.is_activity and a.sessions == [] and a.notes[0][0] == "not_activity"


def test_a_broken_file_keeps_what_decoded_with_a_note(read):
    data = fit_samples.ride()
    a = read(data[: len(data) // 2])
    assert any(kind == "decode_error" for kind, _ in a.notes)


def test_values_that_dont_fit_are_left_blank_with_a_note():
    notes = []
    assert _read.value_for("bool", 3, notes, "x.y") is None and notes == [("unexpected_value", "x.y")]
    assert _read.value_for("time_utc", 100, notes, "x.t") is None and notes[-1][0] == "relative_time"
    assert _read.value_for("text", ["Ride", "", ""], notes, "x.n") == "Ride"  # text ends at Garmin's padding


def test_records_belong_to_a_session_stamped_at_its_start(read):
    a = read(fit_samples.ride(stamped_at_start=True))
    assert len(a.sessions[0].records) == 1200
