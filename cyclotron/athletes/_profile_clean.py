"""The coach profile's fixed choices, and each data section cleaned into its fixed shape before it is saved
(v1 coach_profile.clean, split into one small function per section)."""

from datetime import date

from cyclotron.science import api as science

# Fixed choices in the structured sections (0.6.0).
COMPANY = ("solo", "group", "mixed")
STYLES = ("structured", "unstructured", "mixed")
MIXES = science.MIXES
INJURY_STATUS = ("current", "past")
SOURCES = ("onboarding", "chat", "settings", "coach")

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
MEASURE_UNITS = {"watts_at_z2": "W", "ftp": "W", "best_5min": "W", "best_20min": "W", "weight": "kg"}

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


def _availability(data: dict) -> dict:
    days = [d for d in (_day(x) for x in data.get("days") or []) if d]
    return {"days": sorted(set(days), key=DAYS.index), "long_day": _day(data.get("long_day"))}


def _indoor_setup(data: dict) -> dict:
    return {"trainer": _text(data.get("trainer")), "power_source": _text(data.get("power_source")),
            "erg": _bool(data.get("erg"))}  # fmt: skip


def _bike(bike) -> dict | None:
    if not isinstance(bike, dict) or not _text(bike.get("name")):
        return None
    return {"name": _text(bike.get("name"), 80), "power_meter": bool(_bool(bike.get("power_meter"))),
            "notes": _text(bike.get("notes")), "fit": _text(bike.get("fit"), 5000)}  # fmt: skip


def _kit(data: dict) -> dict:
    return {"bikes": [b for b in map(_bike, data.get("bikes") or []) if b]}


def _current_training(data: dict) -> dict:
    company = _text(data.get("company")).lower()
    return {"company": company if company in COMPANY else None, "notes": _text(data.get("notes"), 600)}


def _training_preferences(data: dict) -> dict:
    style, mix = _text(data.get("style")).lower(), _text(data.get("intensity_mix")).lower()
    return {"style": style if style in STYLES else None, "intensity_mix": mix if mix in MIXES else None,
            "notes": _text(data.get("notes"), 600)}  # fmt: skip


def _other_activities(data: dict) -> dict:
    return {"activities": [{"name": _text(i.get("name"), 60), "notes": _text(i.get("notes"))}
                           for i in data.get("activities") or [] if isinstance(i, dict) and _text(i.get("name"))]}  # fmt: skip


def _injury(item) -> dict | None:
    if not isinstance(item, dict) or not _text(item.get("area")):
        return None
    status = _text(item.get("status")).lower()
    return {"area": _text(item.get("area"), 80), "status": status if status in INJURY_STATUS else "current",
            "notes": _text(item.get("notes"))}  # fmt: skip


def _injuries(data: dict) -> dict:
    items = [i for i in map(_injury, data.get("injuries") or []) if i]
    return {"injuries": items, "none": bool(_bool(data.get("none"))) and not items,
            "notes": _text(data.get("notes"), 600)}  # fmt: skip


def _by(value) -> str | None:
    try:
        return date.fromisoformat(str(value)[:10]).isoformat() if value else None
    except ValueError:
        return None


def _target_value(value) -> int | float | None:
    """Any positive number for a figure goal's target; unknown range so no upper/lower bound is invented."""
    if value in (None, "") or isinstance(value, bool):
        return None
    try:
        num = float(str(value).strip())
    except ValueError:
        return None
    if not (num > 0) or num != num or num == float("inf"):
        return None
    return int(num) if num.is_integer() else round(num, 2)


def _goal(goal) -> dict | None:
    if not isinstance(goal, dict):
        return None
    kind = goal.get("type") if goal.get("type") in GOAL_TYPES else "general"
    measure = goal.get("measure") if goal.get("measure") in MEASURES else None
    text, target = _text(goal.get("text"), 500), _text(goal.get("target"), 120)
    target_value = _target_value(goal.get("target_value")) if kind == "metric" and measure in MEASURE_UNITS else None
    if not (text or target or measure or target_value is not None):
        return None
    return {"type": kind, "measure": measure if kind == "metric" else None, "target": target,
            "target_value": target_value, "by": _by(goal.get("by")), "text": text}  # fmt: skip


def _goals(data: dict) -> dict:
    return {"goals": [g for g in map(_goal, data.get("goals") or []) if g]}


def _coach_settings(data: dict) -> dict:
    out = {k: data[k] for k, options in COACH_SETTINGS.items() if data.get(k) in options}
    out.setdefault("language", "English")
    return out


CLEANERS = {"availability": _availability, "indoor_setup": _indoor_setup, "kit": _kit,
            "current_training": _current_training, "training_preferences": _training_preferences,
            "other_activities": _other_activities, "injuries": _injuries, "goals": _goals,
            "coach_settings": _coach_settings}  # fmt: skip


def clean(section: str, data) -> dict | None:
    """The data for a data section in its fixed shape, or None if it can't be read."""
    cleaner = CLEANERS.get(section)
    return cleaner(data) if cleaner and isinstance(data, dict) else None
