"""Ports v1 tests/test_ftp_and_hr.py (value rules) and annex E.18."""

from datetime import date

import pytest

from cyclotron.athletes import _values, api
from cyclotron.platform import api as platform


def test_ftp_on_a_day_uses_the_entry_in_force_or_the_first():
    entries = [{"valid_from": "2026-11-25", "value": 112}, {"valid_from": "2026-11-27", "value": 105}]
    assert _values.on(entries, date(2026, 9, 5), True)["value"] == 112
    assert _values.on(entries, date(2026, 11, 26), True)["value"] == 112
    assert _values.on(entries, date(2026, 11, 28), True)["value"] == 105
    assert _values.on([], date(2026, 11, 28), True) is None
    assert api.from_test(118) == 112


def test_critical_power_two_point_model():
    # CP = (108*1200 - 130*300) / 900 = 100.67; W' = (130 - 100.67) * 300 = 8.8 kJ
    assert api.critical_power(130, 108) == {"cp": 101, "w_prime_kj": 8.8}
    assert api.critical_power(100, 108) is None


def test_max_hr_for_a_ride_date():
    api.add_value(1, "max_hr", 179, "settings", date(2026, 11, 1))
    api.add_value(1, "max_hr", 186, "settings", date(2026, 11, 25))
    assert api.values_on(1, date(2026, 10, 1))["max_hr"]["value"] == 179  # before the first entry
    assert api.values_on(1, date(2026, 11, 23))["max_hr"]["value"] == 179
    assert api.values_on(1, date(2026, 11, 26))["max_hr"]["value"] == 186


def test_typed_and_test_ftp_on_one_day_both_stay_and_the_label_off_brings_the_typed_one_back():
    """v1 G16, decision 0110."""
    day = date(2026, 11, 27)
    api.add_value(1, "ftp", 112, "manual", day)
    api.add_value(1, "ftp", 118, "test", day, activity_id=7, method="20-minute test")
    assert api.values_on(1, day)["ftp"]["value"] == 118
    assert api.replace_test(1, 7) == 1
    assert api.values_on(1, day)["ftp"]["value"] == 112


def test_a_same_day_correction_replaces_but_keeps_the_earlier_entry():
    """v1 G40, decision 0110."""
    day = date(2026, 11, 25)
    api.add_value(1, "max_hr", 185, "settings", day)
    api.add_value(1, "max_hr", 186, "settings", day)
    assert api.values_on(1, day)["max_hr"]["value"] == 186
    with platform.connect() as conn:
        assert tuple(conn.execute("SELECT COUNT(*), COUNT(replaced_utc) FROM athletes_values").fetchone()) == (2, 1)


def test_weight_comes_from_weigh_ins_and_is_never_backfilled():
    response = {
        "dailyWeightSummaries": [
            {
                "allWeightMetrics": [
                    {
                        "calendarDate": "2026-11-20",
                        "timestampGMT": 1_763_625_600_000,
                        "weight": 68200.0,
                        "bodyFat": 0,
                        "bmi": 22.1,
                    },
                    {
                        "calendarDate": "2026-11-22",
                        "timestampGMT": 1_763_798_400_000,
                        "weight": 67900.0,
                        "bodyFat": 15.2,
                    },
                ]
            }
        ]
    }
    assert api.store_weigh_ins(1, response) == 2
    assert api.store_weigh_ins(1, response) == 0  # known readings are skipped
    assert api.values_on(1, date(2026, 11, 19))["weight"] is None
    weight = api.values_on(1, date(2026, 11, 21))["weight"]
    assert weight["value"] == 68.2 and weight["detail"]["body_fat_pct"] is None and weight["detail"]["bmi"] == 22.1
    assert api.values_on(1, date(2026, 11, 23))["weight"]["value"] == 67.9


def test_cp_is_its_own_value_never_ftp():
    """D2 Part B 7."""
    api.add_value(1, "cp", 240, "test", date(2026, 11, 1), method="two-point 5/20 min")
    on = api.values_on(1, date(2026, 11, 2))
    assert on["cp"]["value"] == 240 and on["ftp"] is None


def test_entry_limits():
    """Annex E.28: limits, comma accepted."""
    assert api.number("250", *api.FTP_W) == 250
    assert api.number("68,2", 30, 200, whole=False) == 68.2
    for bad in ("29", "601", "abc", "250.5"):
        with pytest.raises(ValueError):
            api.number(bad, *api.FTP_W)
    with pytest.raises(ValueError):
        api.number("400", *api.MAX_HR_BPM)
    with pytest.raises(ValueError):
        api.birth_date("1899-12-31", date(2026, 12, 10))
    with pytest.raises(ValueError):
        api.birth_date("2026-12-10", date(2026, 12, 10))
    assert api.birth_date("1978-01-31", date(2026, 12, 10)) == date(1978, 1, 31)


def test_sex_required_for_trimp_is_checked():
    """D2 Part B 1 (inputs): sex saved for TRIMP's weighting only, female or male."""
    api.save_profile(1, name="JP", time_zone="Europe/Berlin", sex="male")
    assert api.profile(1)["sex"] == "male"
    with pytest.raises(Exception):  # noqa: B017 - the database CHECK refuses it
        api.save_profile(1, sex="other")
    with pytest.raises(ValueError):
        api.save_profile(1, time_zone="Mars/Base")


def test_ride_settings_are_dated():
    api.set_ride_setting(1, "spin_up_s", 10, date(2026, 11, 1))
    api.set_ride_setting(1, "set_hr", 120, date(2026, 11, 10))
    api.set_ride_setting(1, "set_hr", None, date(2026, 11, 20))  # blank: back to Z2's middle
    assert api.settings_on(1, date(2026, 11, 15)) == {"erg": None, "spin_up_s": 10, "set_hr": 120}
    assert api.settings_on(1, date(2026, 11, 21))["set_hr"] is None
    with pytest.raises(ValueError):
        api.set_ride_setting(1, "spin_up_s", 90, date(2026, 11, 1))  # 0 to 60 only


def test_settings_on_falls_back_to_coach_profile_erg():
    day = date(2026, 11, 15)
    assert api.settings_on(1, day)["erg"] is None

    api.save_coach_profile(
        1, {"indoor_setup": {"trainer": "Smart", "power_source": "Trainer", "erg": True}}, "settings", True
    )
    assert api.settings_on(1, day)["erg"] is True

    api.save_coach_profile(
        1, {"indoor_setup": {"trainer": "Rollers", "power_source": "Pedals", "erg": False}}, "settings", True
    )
    assert api.settings_on(1, day)["erg"] is False

    # Explicit ride_setting overrides profile fallback
    api.set_ride_setting(1, "erg", 1, date(2026, 11, 10))
    assert api.settings_on(1, day)["erg"] == 1
