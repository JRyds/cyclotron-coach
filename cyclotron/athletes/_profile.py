"""The athlete's profile and dated ride settings (D3 sections 2 and 5).

Entry limits are v1's (annex E.28): FTP 30-600 W, max HR 120-230 bpm, set HR 60-200 bpm, a comma
accepted as the decimal mark. Birth date 1900 to before today (annex E.23, one range).
"""

from datetime import date
from zoneinfo import ZoneInfo, available_timezones

from cyclotron.platform import api as platform
from cyclotron.science import api as science

MAX_HR_BPM = (120, 230)
FTP_W = (30, 600)
WEIGHT_KG = (30, 200)  # v1 routes/settings.py:209 & 0002_new_data_model.py:109; confirmed by JP 16 Dec
SET_HR_BPM = (60, 200)
SPIN_UP_S = (0, 60)  # v1 settings: 0 to 60 seconds
BIRTH_YEAR_FROM = 1900
# Number inputs on the onboarding form: label, min, max, step.
NUMBER_INPUTS = {"max_hr": ("Max heart rate in bpm", MAX_HR_BPM[0], MAX_HR_BPM[1], "1")}
RIDE_SETTINGS = ("erg", "spin_up_s", "set_hr")
PROFILE_FIELDS = ("name", "time_zone", "sex", "birth_date", "power_meter", "chest_strap", "intensity_mix")


def number(text, low: float, high: float, whole: bool = True) -> float | int:
    """A typed number within limits; a comma is read as the decimal mark. Raises ValueError."""
    value = float(str(text).strip().replace(",", "."))
    if not low <= value <= high:
        raise ValueError(f"Must be between {low:g} and {high:g}")
    if whole:
        if not value.is_integer():
            raise ValueError("Must be a whole number")
        return int(value)
    return value


def birth_date(text: str, today: date) -> date:
    day = date.fromisoformat(text.strip())
    if day.year < BIRTH_YEAR_FROM or day >= today:
        raise ValueError(f"Must be from {BIRTH_YEAR_FROM} to before today")
    return day


def save(athlete_id: int, **fields) -> None:
    """Create or update the profile. Unknown fields and bad values are refused."""
    unknown = set(fields) - set(PROFILE_FIELDS)
    if unknown:
        raise ValueError(f"Unknown profile fields {sorted(unknown)}")
    if "time_zone" in fields and fields["time_zone"] not in available_timezones():
        raise ValueError(f"Unknown time zone {fields['time_zone']!r}")
    if fields.get("intensity_mix") not in (None, *science.MIXES):
        raise ValueError(f"Unknown intensity mix {fields['intensity_mix']!r}")
    with platform.connect() as conn:
        exists = conn.execute("SELECT 1 FROM athletes_profiles WHERE athlete_id = ?", (athlete_id,)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO athletes_profiles (athlete_id, name, time_zone) VALUES (?, ?, ?)",
                (athlete_id, fields.get("name", ""), fields.get("time_zone", "Europe/Madrid")),
            )
        for key, value in fields.items():
            conn.execute(f"UPDATE athletes_profiles SET {key} = ? WHERE athlete_id = ?", (value, athlete_id))


def mark_onboarded(athlete_id: int) -> None:
    with platform.connect() as conn:
        conn.execute(
            "UPDATE athletes_profiles SET onboarded_utc = ? WHERE athlete_id = ?", (platform.utc_now(), athlete_id)
        )


def profile(athlete_id: int) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute("SELECT * FROM athletes_profiles WHERE athlete_id = ?", (athlete_id,)).fetchone()
    return dict(row) if row else None


def athlete_ids() -> list[int]:
    with platform.connect() as conn:
        return [r[0] for r in conn.execute("SELECT athlete_id FROM athletes_profiles ORDER BY athlete_id")]


def zone(athlete_id: int) -> ZoneInfo:
    found = profile(athlete_id)
    return ZoneInfo(found["time_zone"] if found else "Europe/Madrid")


def set_ride_setting(athlete_id: int, kind: str, value: float | None, valid_from: date) -> None:
    """A dated ride setting (ERG, spin-up seconds, set HR). None clears it from that day; set HR blank
    means Z2's middle again (annex E.28)."""
    if kind not in RIDE_SETTINGS:
        raise ValueError(kind)
    if kind == "set_hr" and value is not None and not SET_HR_BPM[0] <= value <= SET_HR_BPM[1]:
        raise ValueError(f"Set HR must be between {SET_HR_BPM[0]} and {SET_HR_BPM[1]}")
    if kind == "spin_up_s" and value is not None and not SPIN_UP_S[0] <= value <= SPIN_UP_S[1]:
        raise ValueError(f"Spin-up must be {SPIN_UP_S[0]} to {SPIN_UP_S[1]} seconds")
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO athletes_ride_settings (athlete_id, kind, value, valid_from_date, entered_utc) "
            "VALUES (?, ?, ?, ?, ?)",
            (athlete_id, kind, value, valid_from.isoformat(), platform.utc_now()),
        )


def settings_on(athlete_id: int, day: date) -> dict:
    """Each ride setting in force on a day (the newest entry from on or before it), or None.

    When ride_settings.erg is null, fall back to the coach profile's indoor_setup.erg so checks and packages agree.
    """
    out = dict.fromkeys(RIDE_SETTINGS)
    with platform.connect() as conn:
        for kind in RIDE_SETTINGS:
            row = conn.execute(
                "SELECT value FROM athletes_ride_settings WHERE athlete_id = ? AND kind = ? AND valid_from_date <= ? "
                "ORDER BY valid_from_date DESC, id DESC LIMIT 1",
                (athlete_id, kind, day.isoformat()),
            ).fetchone()
            out[kind] = row["value"] if row else None
    if out["erg"] is None:
        from cyclotron.athletes import _coach_profile

        current = _coach_profile.current(athlete_id)
        sections = (current or {}).get("sections") or {}
        erg = sections.get("week", {}).get("erg")
        if erg is None:
            erg = sections.get("indoor_setup", {}).get("erg")
        if erg is not None:
            out["erg"] = bool(erg)
    return out
