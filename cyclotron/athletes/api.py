"""athletes: profile, dated values (FTP, max HR, weight, CP, W', 5-minute baseline), dated ride settings,
the coach profile and coach settings, and entry limits. Every function takes athlete_id first."""

from datetime import date

from cyclotron.athletes import _coach_profile, _profile, _values
from cyclotron.athletes._coach_profile import COACH_SETTINGS, SECTIONS, check_section
from cyclotron.athletes._profile import (
    FTP_W,
    MAX_HR_BPM,
    SET_HR_BPM,
    WEIGHT_KG,
    athlete_ids,
    birth_date,
    mark_onboarded,
    number,
    profile,
    set_ride_setting,
    settings_on,
    zone,
)
from cyclotron.athletes._profile_clean import COMPANY, DAYS, MEASURE_UNITS, MEASURES, STYLES
from cyclotron.athletes._profile_v2 import (
    AWAY_KINDS,
    DAY_MINUTES,
    EVENT_TYPES,
    FTP_METHODS,
    INJURY_AREAS,
    INTENSITY_MIXES,
    LEG_ACTIVITIES,
    LEG_FATIGUE,
    MAX_HR_METHODS,
    OTHER_ACTIVITIES,
    POWER_MEASURES,
    SESSION_MINUTES,
    TRAINERS,
    V2_SECTIONS,
)
from cyclotron.athletes._values import VALUE_KINDS, add_value, critical_power, from_test, replace_test, store_weigh_ins

__all__ = [
    "AWAY_KINDS",
    "COACH_SETTINGS",
    "COMPANY",
    "DAY_MINUTES",
    "DAYS",
    "EVENT_TYPES",
    "FTP_METHODS",
    "INJURY_AREAS",
    "INTENSITY_MIXES",
    "LEG_ACTIVITIES",
    "LEG_FATIGUE",
    "MAX_HR_METHODS",
    "MEASURE_UNITS",
    "MEASURES",
    "OTHER_ACTIVITIES",
    "POWER_MEASURES",
    "SESSION_MINUTES",
    "STYLES",
    "TRAINERS",
    "V2_SECTIONS",
    "FTP_W",
    "MAX_HR_BPM",
    "SECTIONS",
    "SET_HR_BPM",
    "VALUE_KINDS",
    "WEIGHT_KG",
    "add_value",
    "athlete_ids",
    "birth_date",
    "check_section",
    "clear_coach_profile",
    "coach_profile",
    "coach_settings",
    "compact_coach_profile",
    "critical_power",
    "from_test",
    "history",
    "mark_onboarded",
    "migrate_coach_profile",
    "number",
    "profile",
    "profile_start",
    "replace_test",
    "save_coach_profile",
    "save_profile",
    "set_coach_settings",
    "set_ride_setting",
    "settings_on",
    "store_weigh_ins",
    "values_on",
    "zone",
]


def save_profile(athlete_id: int, **fields) -> None:
    _profile.save(athlete_id, **fields)


def values_on(athlete_id: int, day: date | None) -> dict:
    """{kind: {value, valid_from, method, source, ...} or None} for every value kind on a day."""
    return _values.values_on(athlete_id, day)


def history(athlete_id: int, kind: str) -> list[dict]:
    return _values.history(athlete_id, kind)


def coach_profile(athlete_id: int) -> dict | None:
    return _coach_profile.current(athlete_id)


def save_coach_profile(athlete_id: int, changes: dict, source: str, confirmed: bool = False) -> int:
    return _coach_profile.save(athlete_id, dict(changes), source, confirmed)


def coach_settings(athlete_id: int) -> dict:
    return _coach_profile.settings(athlete_id)


def set_coach_settings(athlete_id: int, values: dict) -> None:
    _coach_profile.set_settings(athlete_id, values)


def compact_coach_profile(athlete_id: int) -> dict | None:
    return _coach_profile.compact(athlete_id)


def profile_start(athlete_id: int) -> str | None:
    return _coach_profile.profile_start(athlete_id)


def migrate_coach_profile(athlete_id: int) -> int | None:
    return _coach_profile.migrate_to_v2(athlete_id)


def clear_coach_profile(athlete_id: int) -> int:
    return _coach_profile.clear_all(athlete_id)
