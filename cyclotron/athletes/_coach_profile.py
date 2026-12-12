"""Each athlete's coach profile: what the coach knows beyond the Garmin data (v1 profile.py).

v2 keeps the whole profile as one versioned document (athletes_coach_profiles): a change saves a new
version and marks the old one replaced, so nothing is overwritten. The profile never holds copies of
figures the app manages (max HR, zones, FTP, weight): `coach` fills those in when it builds a package.
Coach settings live in their own table (athletes_coach_settings) and are shown as the coach_settings section.
"""

import json

from cyclotron.athletes import _profile_models
from cyclotron.athletes._profile_clean import COACH_SETTINGS, DAYS, SOURCES, clean
from cyclotron.platform import api as platform

# Sections in the order the coach and the profile page show them.
SECTIONS = {
    "background": "Sport background",
    "current_training": "Current riding and typical week",
    "availability": "Training days",
    "indoor_setup": "Indoor setup",
    "kit": "Bikes",
    "biomechanics": "Biomechanical data",
    "injuries": "Injuries and niggles",
    "training_preferences": "Training preferences",
    "other_activities": "Other activities that matter",
    "coach_settings": "Coach settings",
    "goals": "Goals",
    "notes": "Other notes from the athlete",
}
DATA_SECTIONS = (
    "current_training",
    "availability",
    "indoor_setup",
    "kit",
    "injuries",
    "training_preferences",
    "other_activities",
    "goals",
    "coach_settings",
)
TEXT_SECTIONS = tuple(s for s in SECTIONS if s not in DATA_SECTIONS)
# Narrative text sections written in note style. Biomechanics (and each bike's fit) are pasted data, left as given.
# How the coach writes text sections (JP 25 Nov): short notes, not sentences about the athlete.
NOTE_STYLE = (
    'Write text sections as short note-style lines, one point per line starting with "- ", like '
    '"- Mainly solo" or "- Left knee niggle on long climbs". No "you", no "I", no name or '
    '"the athlete": just the point. Keep every detail and any instruction the athlete gave.'
)

WEEKDAYS = {day: n for n, day in enumerate(DAYS, start=1)}
DEFAULT_SETTINGS = {"input_level": "suggestions", "detail": "standard", "encouragement": "measured"}  # JP 10 Dec


def check_section(section: str, content) -> dict:
    """A section's content in its checked form. Raises ValueError if it can't be read or doesn't fit."""
    if section in DATA_SECTIONS:
        data = clean(section, content if isinstance(content, dict) else json.loads(content))
        if data is None:
            raise ValueError(f"Unreadable data for {section}")
    else:
        data = {"text": str(content).strip()}
    return _profile_models.check(section, data)


def current(athlete_id: int) -> dict | None:
    """The newest profile version: {version, sections, source, created_utc, confirmed_utc}, or None."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT * FROM athletes_coach_profiles WHERE athlete_id = ? AND replaced_utc IS NULL "
            "ORDER BY version DESC LIMIT 1",
            (athlete_id,),
        ).fetchone()
    if row is None:
        return None
    return {
        "version": row["version"],
        "sections": json.loads(row["sections_json"]),
        "source": row["source"],
        "created_utc": row["created_utc"],
        "confirmed_utc": row["confirmed_utc"],
    }


def save(athlete_id: int, changes: dict, source: str, confirmed: bool = False) -> int:
    """Save a new version with the changed sections checked and merged into the current ones. Returns
    the new version number. coach_settings goes to its own table."""
    if source not in SOURCES:
        raise ValueError(f"Unknown source {source!r}")
    if "coach_settings" in changes:
        set_settings(
            athlete_id, _profile_models.check("coach_settings", clean("coach_settings", changes.pop("coach_settings")))
        )
    unknown = set(changes) - set(SECTIONS)
    if unknown:
        raise ValueError(f"Unknown sections {sorted(unknown)}")
    now_row = current(athlete_id)
    sections = dict(now_row["sections"]) if now_row else {}
    sections.update({key: check_section(key, value) for key, value in changes.items()})
    version = (now_row["version"] if now_row else 0) + 1
    now = platform.utc_now()
    with platform.connect() as conn:
        conn.execute(
            "UPDATE athletes_coach_profiles SET replaced_utc = ? WHERE athlete_id = ? AND replaced_utc IS NULL",
            (now, athlete_id),
        )
        conn.execute(
            "INSERT INTO athletes_coach_profiles (athlete_id, version, schema_version, sections_json, source, "
            "created_utc, confirmed_utc) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                athlete_id,
                version,
                _profile_models.SCHEMA_VERSION,
                json.dumps(sections, sort_keys=True),
                source,
                now,
                now if confirmed else None,
            ),
        )
    return version


def history(athlete_id: int) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT version, source, created_utc, confirmed_utc FROM athletes_coach_profiles WHERE athlete_id = ? "
            "ORDER BY version",
            (athlete_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def settings(athlete_id: int) -> dict:
    """The coach settings in force, or the defaults (D3 section 5)."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT input_level, detail, encouragement FROM athletes_coach_settings WHERE athlete_id = ?", (athlete_id,)
        ).fetchone()
    return dict(row) if row else dict(DEFAULT_SETTINGS)


def set_settings(athlete_id: int, values: dict) -> None:
    merged = settings(athlete_id) | {k: v for k, v in values.items() if k in DEFAULT_SETTINGS and v is not None}
    for key, value in merged.items():
        if value not in COACH_SETTINGS[key]:
            raise ValueError(f"{key} {value!r}")
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO athletes_coach_settings (athlete_id, input_level, detail, encouragement, updated_utc) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT (athlete_id) DO UPDATE SET input_level = excluded.input_level, "
            "detail = excluded.detail, encouragement = excluded.encouragement, updated_utc = excluded.updated_utc",
            (athlete_id, merged["input_level"], merged["detail"], merged["encouragement"], platform.utc_now()),
        )
