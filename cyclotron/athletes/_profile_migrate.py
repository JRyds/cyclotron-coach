"""Non-destructive conversion from v1 coach profiles to v2 structured sections (onboarding.md §3)."""

from datetime import date

from cyclotron.athletes._profile_v2 import (
    EVENT_TYPES,
    INJURY_AREAS,
    LEG_ACTIVITIES,
    OTHER_ACTIVITIES,
    POWER_MEASURES,
    TRAINERS,
    V2_MODELS,
)

_TRAINER_WORDS = (
    ("smart", "smart_trainer"),
    ("kickr", "smart_trainer"),
    ("tacx", "smart_trainer"),
    ("neo", "smart_trainer"),
    ("direto", "smart_trainer"),
    ("zwift", "smart_trainer"),
    ("roller", "rollers"),
    ("basic", "basic_trainer"),
    ("fluid", "basic_trainer"),
    ("mag", "basic_trainer"),
    ("none", "no_indoor"),
    ("outdoor", "no_indoor"),
)
_ACTIVITY_WORDS = (
    ("strength", "strength"),
    ("gym", "strength"),
    ("lift", "strength"),
    ("weight", "strength"),
    ("bodyweight", "strength"),
    ("walk", "walking"),
    ("hike", "hiking"),
    ("run", "running"),
    ("jog", "running"),
    ("swim", "swimming"),
    ("yoga", "yoga"),
    ("mobil", "yoga"),
    ("stretch", "yoga"),
)
_INJURY_WORDS = (
    ("knee", "knee"),
    ("hip", "hip"),
    ("back", "lower_back"),
    ("lumbar", "lower_back"),
    ("neck", "neck_shoulder"),
    ("shoulder", "neck_shoulder"),
    ("hand", "hand_wrist"),
    ("wrist", "hand_wrist"),
    ("foot", "foot_ankle"),
    ("ankle", "foot_ankle"),
    ("achilles", "foot_ankle"),
)
_EVENT_WORDS = (
    ("brevet", "brevet"),
    ("audax", "brevet"),
    ("race", "race"),
    ("crit", "race"),
    ("multi", "multi_day"),
    ("tour", "multi_day"),
    ("stage", "multi_day"),
)


def _match_word(text: str, table: tuple[tuple[str, str], ...], default: str) -> str:
    low = (text or "").strip().lower()
    for needle, target in table:
        if needle in low:
            return target
    return default


def _convert_week(old: dict) -> dict | None:
    avail = old.get("availability") or {}
    indoor = old.get("indoor_setup") or {}
    days = {d: None for d in avail.get("days") or []}
    if not days and not indoor:
        return None
    trainer_raw = (indoor.get("trainer") or "").strip()
    trainer = _match_word(trainer_raw, _TRAINER_WORDS, "other") if trainer_raw else None
    if trainer not in TRAINERS:
        trainer = None
    return {
        "days": days,
        "trainer": trainer,
        "trainer_other": trainer_raw[:40] if trainer == "other" else "",
        "erg": indoor.get("erg") if trainer == "smart_trainer" else None,
    }


def _convert_other(old: dict) -> dict:
    raw = (old.get("other_activities") or {}).get("activities") or []
    seen: set[str] = set()
    sessions = []
    for item in raw:
        name = (item.get("name") or "").strip()
        if not name:
            continue
        act = _match_word(name, _ACTIVITY_WORDS, "other")
        if act not in OTHER_ACTIVITIES or act in seen:
            continue
        seen.add(act)
        sessions.append(
            {
                "activity": act,
                "name": name[:40] if act == "other" else "",
                "times": 1,
                "days": [],
                "minutes": 30,
                "legs": "a_little" if act in LEG_ACTIVITIES else None,
            }
        )
        if len(sessions) == 6:
            break
    return {"sessions": sessions}


def _convert_injuries(old: dict) -> tuple[dict, list[str]]:
    raw = (old.get("injuries") or {}).get("injuries") or []
    overflow: list[str] = []
    items = []
    for inj in raw:
        if inj.get("status") == "past":
            continue
        area_raw = (inj.get("area") or "").strip()
        if not area_raw:
            continue
        area = _match_word(area_raw, _INJURY_WORDS, "other")
        if area not in INJURY_AREAS:
            area = "other"
        note = (inj.get("notes") or "").strip()
        if len(note) > 100:
            overflow.append(f"{area_raw}: {note[100:].strip()}")
            note = note[:100]
        items.append({"area": area, "area_other": area_raw[:40] if area == "other" else "", "note": note})
        if len(items) == 5:
            break
    if (old.get("injuries") or {}).get("notes"):
        overflow.append(old["injuries"]["notes"].strip())
    return {"has_injury": bool(items), "injuries": items}, overflow


def _convert_goals(old: dict) -> dict:
    raw = (old.get("goals") or {}).get("goals") or []
    goals = []
    for g in raw:
        gtype = g.get("type")
        by = g.get("by")
        if by:
            try:
                date.fromisoformat(str(by)[:10])
                by = str(by)[:10]
            except ValueError:
                by = None
        if gtype == "metric" and g.get("measure") in POWER_MEASURES:
            val = g.get("target_value")
            if val is not None and 30 <= val <= 600 and by:
                goals.append(
                    {
                        "kind": "metric",
                        "measure": g["measure"],
                        "target_value": val,
                        "event_name": "",
                        "event_type": None,
                        "days": None,
                        "distance_km": None,
                        "climbing_m": None,
                        "by": by,
                        "main": False,
                    }
                )
        elif gtype == "event" and by:
            title = ((g.get("text") or g.get("target") or "").strip())[:60]
            if title:
                etype = _match_word(title, _EVENT_WORDS, "gran_fondo")
                if etype not in EVENT_TYPES:
                    etype = "gran_fondo"
                goals.append(
                    {
                        "kind": "event",
                        "measure": None,
                        "target_value": None,
                        "event_name": title,
                        "event_type": etype,
                        "days": 2 if etype == "multi_day" else None,
                        "distance_km": None,
                        "climbing_m": None,
                        "by": by,
                        "main": False,
                    }
                )
        if len(goals) == 3:
            break
    if goals:
        goals[0]["main"] = True
        return {"maintenance": False, "goals": goals}
    return {"maintenance": True, "goals": []}


def migrate_v1_to_v2(old_sections: dict) -> dict:
    """Convert v1 profile sections into v2 sections. Idempotent if already v2."""
    if any(k in V2_MODELS for k in old_sections):
        return dict(old_sections)
    out: dict = {}
    week = _convert_week(old_sections)
    if week is not None:
        out["week"] = week
    out["other_sessions"] = _convert_other(old_sections)
    out["away"] = {"ranges": []}
    out["goals_v2"] = _convert_goals(old_sections)
    injuries, overflow = _convert_injuries(old_sections)
    out["injuries_v2"] = injuries
    mix = (old_sections.get("training_preferences") or {}).get("intensity_mix") or "not_sure"
    paragraphs = [
        p
        for p in (
            (old_sections.get("notes") or {}).get("text", "").strip(),
            (old_sections.get("current_training") or {}).get("notes", "").strip(),
            (old_sections.get("training_preferences") or {}).get("notes", "").strip(),
            *overflow,
        )
        if p
    ]
    out["preferences"] = {"intensity_mix": mix, "notes": "\n\n".join(paragraphs)}
    return out
