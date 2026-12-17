"""Each athlete's coach profile: what the coach knows beyond the Garmin data (v1 profile.py).

v2 keeps the whole profile as one versioned document (athletes_coach_profiles): a change saves a new
version and marks the old one replaced, so nothing is overwritten. The profile never holds copies of
figures the app manages (max HR, zones, FTP, weight): `coach` fills those in when it builds a package.
Coach settings live in their own table (athletes_coach_settings) and are shown as the coach_settings section.
"""

import json

from cyclotron.athletes import _profile_migrate, _profile_models, _profile_v2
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
    if section in _profile_v2.V2_MODELS:
        data = content if isinstance(content, dict) else json.loads(content)
        return _profile_v2.check_v2(section, data)
    if section in DATA_SECTIONS:
        data = clean(section, content if isinstance(content, dict) else json.loads(content))
        if data is None:
            raise ValueError(f"Unreadable data for {section}")
    else:
        data = {"text": str(content).strip()}
    return _profile_models.check(section, data)


def current(athlete_id: int) -> dict | None:
    """The newest profile version: {version, schema_version, sections, source, created_utc, confirmed_utc}, or None."""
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
        "schema_version": row["schema_version"],
        "sections": json.loads(row["sections_json"]),
        "source": row["source"],
        "created_utc": row["created_utc"],
        "confirmed_utc": row["confirmed_utc"],
    }


def save(athlete_id: int, changes: dict, source: str, confirmed: bool = False) -> int:
    """Save a new version with the changed sections checked and merged into the current ones. Returns
    the new version number. coach_settings goes to its own table."""
    if source not in (*SOURCES, "migration"):
        raise ValueError(f"Unknown source {source!r}")
    pending = dict(changes)
    new_settings = None
    if "coach_settings" in pending:
        new_settings = _profile_models.check("coach_settings", clean("coach_settings", pending.pop("coach_settings")))
    allowed = set(SECTIONS) | set(_profile_v2.V2_MODELS)
    unknown = set(pending) - allowed
    if unknown:
        raise ValueError(f"Unknown sections {sorted(unknown)}")
    now_row = current(athlete_id)
    sections = dict(now_row["sections"]) if now_row else {}
    if source == "migration":
        sections = dict(pending)
    else:
        sections.update({key: check_section(key, value) for key, value in pending.items()})
    settings_changed = False
    if new_settings is not None:
        before = settings(athlete_id)
        set_settings(athlete_id, new_settings)
        settings_changed = settings(athlete_id) != before
    if now_row and source in ("onboarding", "settings") and sections == now_row["sections"] and not settings_changed:
        return now_row["version"]
    is_v2 = any(k in _profile_v2.V2_MODELS for k in sections)
    schema_ver = _profile_v2.SCHEMA_VERSION_V2 if is_v2 else _profile_models.SCHEMA_VERSION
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
                schema_ver,
                json.dumps(sections, sort_keys=True),
                source,
                now,
                now if confirmed else None,
            ),
        )
    return version


def migrate_to_v2(athlete_id: int) -> int | None:
    """Convert a stored v1 profile into a new v2 version (source='migration'). Idempotent."""
    now_row = current(athlete_id)
    if now_row is None or now_row["schema_version"] >= _profile_v2.SCHEMA_VERSION_V2:
        return None
    converted = _profile_migrate.migrate_v1_to_v2(now_row["sections"])
    return save(athlete_id, converted, "migration", confirmed=False)


def profile_start(athlete_id: int) -> str | None:
    """UTC timestamp of the latest onboarding or settings profile save (old-notes cutoff, onboarding.md §6)."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT MAX(created_utc) FROM athletes_coach_profiles "
            "WHERE athlete_id = ? AND source IN ('onboarding', 'settings')",
            (athlete_id,),
        ).fetchone()
    return row[0] if row and row[0] else None


def compact(athlete_id: int) -> dict | None:
    """Compact coach-facing profile JSON for coach packages."""
    now_row = current(athlete_id)
    return _profile_v2.compact_for_coach(now_row["sections"]) if now_row else None


def clear_all(athlete_id: int) -> int:
    """Delete all coach profile versions and reset coach settings for one athlete (Start again)."""
    with platform.connect() as conn:
        cur = conn.execute("DELETE FROM athletes_coach_profiles WHERE athlete_id = ?", (athlete_id,))
        conn.execute("DELETE FROM athletes_coach_settings WHERE athlete_id = ?", (athlete_id,))
        return cur.rowcount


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
