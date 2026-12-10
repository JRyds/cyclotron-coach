"""health: v1's reading of Garmin's responses, the extra readings (D2 section 9), never estimated."""

from datetime import date

from cyclotron.health import api

SLEEP = {"dailySleepDTO": {"sleepTimeSeconds": 27000, "deepSleepSeconds": 5400, "avgHeartRate": 51.6,
                           "averageRespirationValue": 14.5, "sleepStartTimestampGMT": 1765317600000}}  # fmt: skip
SUMMARY = {"data": [{"heartRate": {"restingValue": 48, "maxValue": 160}, "movement": {"steps": {"value": 9000.0}}}]}


def test_extra_readings_are_typed_and_kinds_merge():
    day = date(2026, 12, 10)
    api.save_day(1, day, {"sleep": SLEEP})
    api.save_day(1, day, {"summary": SUMMARY, "hrv": [{"lastNightAvg": 55}]})
    row = api.days(1, day, day)[0]
    assert (row["sleep_s"], row["overnight_hr"], row["breathing_brpm"]) == (27000, 52, 14.5)
    assert (row["resting_hr"], row["hr_high"], row["steps"], row["hrv_overnight_ms"]) == (48, 160, 9000, 55)
    assert row["sleep_start_utc"] == "2025-12-09T22:00:00Z" and '"deep": 5400' in row["sleep_stages_json"]


def test_a_day_with_no_data_stays_blank():
    day = date(2026, 12, 10)
    api.save_day(1, day, {"sleep": {"dailySleepDTO": {"sleepTimeSeconds": 0}}})
    assert api.days(1, day, day)[0]["sleep_s"] is None
    assert api.missing(1, date(2026, 12, 9), day, "resting_hr") == [date(2026, 12, 9), day]
