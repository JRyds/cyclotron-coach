"""Each athlete's coach profile: what the coach knows beyond the Garmin data (v1 profile.py).

v2 keeps the whole profile as one versioned document (athletes_coach_profiles): a change saves a new
version and marks the old one replaced, so nothing is overwritten. The profile never holds copies of
figures the app manages (max HR, zones, FTP, weight): `coach` fills those in when it builds a package.
Coach settings live in their own table (athletes_coach_settings) and are shown as the coach_settings section.
"""

import json
from datetime import date

from cyclotron.athletes import _profile_models
from cyclotron.platform import api as platform
from cyclotron.science import api as science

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
# Fixed choices in the structured sections (0.6.0).
COMPANY = ("solo", "group", "mixed")
STYLES = ("structured", "unstructured", "mixed")
MIXES = science.MIXES
INJURY_STATUS = ("current", "past")
SOURCES = ("onboarding", "chat", "settings", "coach")

# How the coach writes text sections (JP 25 Nov): short notes, not sentences about the athlete.
NOTE_STYLE = (
    'Write text sections as short note-style lines, one point per line starting with "- ", like '
    '"- Mainly solo" or "- Left knee niggle on long climbs". No "you", no "I", no name or '
    '"the athlete": just the point. Keep every detail and any instruction the athlete gave.'
)

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
GOAL_TYPES = ("metric", "event", "general")
# What a metric goal measures. Shown with the athlete's current figures filled in.
MEASURES = {
    "watts_at_z2": "Watts at the middle of Z2",
    "ftp": "FTP",
    "best_5min": "Best 5-minute power",
    "best_20min": "Best 20-minute power",
    "weight": "Weight",
    "other": "Other",
}

# Fixed choices for the coach settings, used by onboarding buttons and the profile page.
COACH_SETTINGS = {
    "input_level": ["reviews only", "questions", "suggestions"],
    "detail": ["brief", "standard", "full"],
    "encouragement": ["measured", "moderate", "plenty"],
    "language": ["English"],  # more later; onboarding doesn't ask for now
}


# ---------- cleaning data before it's saved ----------


def _text(value, limit: int = 300) -> str:
    return str(value).strip()[:limit] if value not in (None, "") else ""


def _bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.lower() in ("yes", "true", "1"):
        return True
    if isinstance(value, str) and value.lower() in ("no", "false", "0"):
        return False
    return None


def _day(value) -> str | None:
    value = _text(value).capitalize()
    return next((d for d in DAYS if d.startswith(value[:3])), None) if len(value) >= 3 else None


def clean(section: str, data) -> dict | None:
    """The data for a data section in its fixed shape, or None if it can't be read."""
    if not isinstance(data, dict):
        return None
    if section == "availability":
        days = [d for d in (_day(x) for x in data.get("days") or []) if d]
        return {"days": sorted(set(days), key=DAYS.index), "long_day": _day(data.get("long_day"))}
    if section == "indoor_setup":
        return {
            "trainer": _text(data.get("trainer")),
            "power_source": _text(data.get("power_source")),
            "erg": _bool(data.get("erg")),
        }
    if section == "kit":
        bikes = []
        for bike in data.get("bikes") or []:
            if isinstance(bike, dict) and _text(bike.get("name")):
                bikes.append(
                    {
                        "name": _text(bike.get("name"), 80),
                        "power_meter": bool(_bool(bike.get("power_meter"))),
                        "notes": _text(bike.get("notes")),
                        "fit": _text(bike.get("fit"), 5000),
                    }
                )
        return {"bikes": bikes}
    if section == "current_training":
        company = _text(data.get("company")).lower()
        return {"company": company if company in COMPANY else None, "notes": _text(data.get("notes"), 600)}
    if section == "training_preferences":
        style = _text(data.get("style")).lower()
        mix = _text(data.get("intensity_mix")).lower()
        return {
            "style": style if style in STYLES else None,
            "intensity_mix": mix if mix in MIXES else None,
            "notes": _text(data.get("notes"), 600),
        }
    if section == "other_activities":
        items = []
        for item in data.get("activities") or []:
            if isinstance(item, dict) and _text(item.get("name")):
                items.append({"name": _text(item.get("name"), 60), "notes": _text(item.get("notes"))})
        return {"activities": items}
    if section == "injuries":
        items = []
        for item in data.get("injuries") or []:
            if isinstance(item, dict) and _text(item.get("area")):
                status = _text(item.get("status")).lower()
                items.append(
                    {
                        "area": _text(item.get("area"), 80),
                        "status": status if status in INJURY_STATUS else "current",
                        "notes": _text(item.get("notes")),
                    }
                )
        return {
            "injuries": items,
            "none": bool(_bool(data.get("none"))) and not items,
            "notes": _text(data.get("notes"), 600),
        }
    if section == "goals":
        goals = []
        for goal in data.get("goals") or []:
            if not isinstance(goal, dict):
                continue
            kind = goal.get("type") if goal.get("type") in GOAL_TYPES else "general"
            measure = goal.get("measure") if goal.get("measure") in MEASURES else None
            by = None
            try:
                by = date.fromisoformat(str(goal.get("by"))[:10]).isoformat() if goal.get("by") else None
            except ValueError:
                pass
            text = _text(goal.get("text"), 500)
            target = _text(goal.get("target"), 120)
            if text or target or measure:
                goals.append(
                    {
                        "type": kind,
                        "measure": measure if kind == "metric" else None,
                        "target": target,
                        "by": by,
                        "text": text,
                    }
                )
        return {"goals": goals}
    if section == "coach_settings":
        out = {k: data[k] for k, options in COACH_SETTINGS.items() if data.get(k) in options}
        out.setdefault("language", "English")
        return out
    return None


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
