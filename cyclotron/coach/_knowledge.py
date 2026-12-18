"""Deterministic 3-layer coaching knowledge loader (docs/d2/coaching-architecture.md).

Layer 1 (always): core.
Layer 2 (at most one, by call kind): ride_note | planning_core | flag_wording.
Layer 3 (triggered by profile, live data, or conversation): active discipline module (gran_fondo | race | brevet | multi_day),
plus recovery_and_breaks, tests_and_thresholds, strength_and_other_sports.

Loaded modules stay monotonic within a multi-turn thread so Anthropic prompt caching holds.
"""

import re
from datetime import date, timedelta
from pathlib import Path

from cyclotron.athletes import api as athletes

KNOWLEDGE_DIR = Path(__file__).parent / "knowledge"
CACHED = {"type": "ephemeral"}
ALL_MODULES = (
    "core",
    "ride_note",
    "planning_core",
    "flag_wording",
    "gran_fondo",
    "race",
    "brevet",
    "multi_day",
    "recovery_and_breaks",
    "tests_and_thresholds",
    "strength_and_other_sports",
)
DISCIPLINE_MODULES = frozenset(("gran_fondo", "race", "brevet", "multi_day"))
VALID_MODULES = frozenset(ALL_MODULES)

_RECOVERY_RE = re.compile(
    r"\b(tired|fatigue|fatigued|exhausted|ill|illness|sick|cold|flu|sleep|insomnia|recovery|recover|overreach|break|holiday|away|rest day)\b",
    re.IGNORECASE,
)
_TEST_RE = re.compile(
    r"\b(ftp|cp|critical power|w'|w prime|max hr|max heart rate|zones?|retest|test|ramp test|threshold)\b",
    re.IGNORECASE,
)
_STRENGTH_RE = re.compile(
    r"\b(strength|lift|lifting|gym|weights|bodyweight|squat|deadlift|run|running|walk|walking|hike|hiking|swim|swimming|yoga)\b",
    re.IGNORECASE,
)


def _text_blob(package: dict | None, msgs: list[dict] | None) -> str:
    parts: list[str] = []
    if msgs:
        for m in msgs:
            if m.get("text"):
                parts.append(str(m["text"]))
    if package:
        log = package.get("log") or {}
        for k in ("notes", "set_out_to_do"):
            if log.get(k):
                parts.append(str(log[k]))
        hr_check = log.get("hr_check") or {}
        if hr_check.get("athlete_said"):
            parts.append(str(hr_check["athlete_said"]))
    return " ".join(parts)


def _morning_marker_on(package: dict | None) -> bool:
    markers = ((package or {}).get("day") or {}).get("markers")
    if isinstance(markers, dict):
        return any(isinstance(v, dict) and bool(v.get("on")) for v in markers.values())
    return False


def _recent_break(breaks: list[dict] | None, day: date | None) -> bool:
    if not breaks or day is None:
        return False
    floor = day - timedelta(days=14)
    for b in breaks:
        end_raw = b.get("end_date")
        if not end_raw:
            continue
        try:
            end_d = date.fromisoformat(str(end_raw)[:10])
            start_d = date.fromisoformat(str(b["start_date"])[:10]) if b.get("start_date") else end_d
        except ValueError:
            continue
        if start_d <= day and end_d >= floor:
            return True
    return False


def _has_other_sports(profile: dict | None) -> bool:
    if not profile:
        return False
    if (profile.get("other_sessions") or {}).get("sessions"):
        return True
    if (profile.get("other_activities") or {}).get("activities"):
        return True
    return False


def _main_discipline(profile: dict | None) -> str | None:
    gsec = (profile or {}).get("goals_v2") or {}
    if gsec.get("maintenance"):
        return None
    for g in gsec.get("goals") or []:
        if g.get("main") and g.get("kind") == "event":
            et = g.get("event_type")
            return et if et in DISCIPLINE_MODULES else None
    return None


def select(
    kind: str,
    *,
    profile: dict | None = None,
    package: dict | None = None,
    msgs: list[dict] | None = None,
    allow_plan: bool = False,
    prior: list[str] | None = None,
    day: date | None = None,
    breaks: list[dict] | None = None,
) -> list[str]:
    """Deterministically select Layer 1, Layer 2, and Layer 3 modules in canonical order."""
    chosen: set[str] = {"core"}

    # Layer 2: by call kind (+ planning_core whenever planning is active with a plan part)
    if kind in ("check", "note", "reply"):
        chosen.add("ride_note")
    if kind == "plan" or allow_plan or (package is not None and "plan" in package):
        chosen.add("planning_core")
    elif kind == "flag":
        chosen.add("flag_wording")

    # Layer 3: active discipline module (at most one, only when Main Goal is a matching event)
    if kind != "flag":
        disc = _main_discipline(profile)
        if disc:
            chosen.add(disc)

    # Layer 3: context add-ons
    blob = _text_blob(package, msgs)
    has_away = bool(((profile or {}).get("away") or {}).get("ranges"))
    if _morning_marker_on(package) or _recent_break(breaks, day) or has_away or _RECOVERY_RE.search(blob):
        chosen.add("recovery_and_breaks")

    plan_part = (package or {}).get("plan") or {}
    log_intent = str(((package or {}).get("log") or {}).get("set_out_to_do") or "").lower()
    if (plan_part.get("ftp_check") or {}).get("on") or "test" in log_intent or _TEST_RE.search(blob):
        chosen.add("tests_and_thresholds")

    sport = ((package or {}).get("activity") or {}).get("sport")
    if _has_other_sports(profile) or (sport and sport != "cycling") or _STRENGTH_RE.search(blob):
        chosen.add("strength_and_other_sports")

    # Monotonic across turns in a thread (discipline always tracks current Main Goal)
    if prior:
        for name in prior:
            if name in VALID_MODULES and name not in DISCIPLINE_MODULES:
                chosen.add(name)

    return [m for m in ALL_MODULES if m in chosen]


def read_module(name: str) -> str:
    return (KNOWLEDGE_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def render(modules: list[str], *, is_v2_profile: bool = False) -> list[dict]:
    """Assemble cached system prompt blocks: Layer 1 (core) cached, then Layer 2+3 cached."""
    section_keys = athletes.V2_SECTIONS if is_v2_profile else tuple(athletes.SECTIONS)
    core_text = (
        read_module("core")
        + "\n\nThe coach profile's section names, the only keys a coach_profile action may use: "
        + ", ".join(section_keys)
    )
    blocks = [{"type": "text", "text": core_text, "cache_control": CACHED}]
    extra = [read_module(m) for m in modules if m != "core"]
    if extra:
        blocks.append({"type": "text", "text": "\n\n".join(extra), "cache_control": CACHED})
    return blocks
