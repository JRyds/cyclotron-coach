"""What one coach call is sent, in cache order (D3 section 7.2).

1. House rules and the coaching methods (system, cached). 2. The athlete (cached). 3. The package (cached).
4. The conversation and the stage. Each part is rendered as JSON in a fixed order with no "now" in it, so an
unchanged part is byte-identical and the cache holds across the check, the answers and the note.
"""

import json
from datetime import date, datetime
from pathlib import Path

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import _history, _knowledge, _parts, _store
from cyclotron.coach._plan_part import plan_part as plan_part  # noqa: F401 - re-exported for slice 5
from cyclotron.trends import api as trends

HERE = Path(__file__).parent
FULL_SPORTS = ("cycling", "running", "hiking")  # v1 coach_package.FULL_SPORTS
LONG_WALK_M, LONG_WALK_S = 6000, 5400  # v1: walks of 6 km or 90 minutes get a full note
MAX_SECTIONS = {"brief": 1, "standard": 2, "full": 3}  # D2: detail sets the most sections
CACHED = {"type": "ephemeral"}


def prior_modules(athlete_id: int, msgs: list[dict] | None) -> list[str]:
    """Collect modules previously loaded in this thread so Layer 3 stays monotonic for prompt caching."""
    seen: list[str] = []
    for m in msgs or ():
        pid = m.get("package_id")
        if not pid:
            continue
        pkg = _store.package(athlete_id, pid)
        for name in ((pkg or {}).get("sections") or {}).get("modules") or ():
            if name not in seen:
                seen.append(name)
    return seen


def modules_for(
    kind: str,
    *,
    athlete_id: int | None = None,
    package: dict | None = None,
    msgs: list[dict] | None = None,
    allow_plan: bool = False,
    day: date | None = None,
) -> list[str]:
    """Select the exact coaching knowledge modules for one call."""
    prof_row = athletes.coach_profile(athlete_id) if athlete_id is not None else None
    profile = (prof_row or {}).get("sections")
    breaks = trends.breaks(athlete_id) if athlete_id is not None else None
    prior = prior_modules(athlete_id, msgs) if athlete_id is not None else None
    return _knowledge.select(
        kind,
        profile=profile,
        package=package,
        msgs=msgs,
        allow_plan=allow_plan,
        prior=prior,
        day=day,
        breaks=breaks,
    )


def system(
    kind: str,
    *,
    athlete_id: int | None = None,
    package: dict | None = None,
    msgs: list[dict] | None = None,
    allow_plan: bool = False,
    day: date | None = None,
    modules: list[str] | None = None,
) -> list[dict]:
    """Assemble the 3-layer cached system prompt for one coach call."""
    chosen = (
        modules
        if modules is not None
        else modules_for(kind, athlete_id=athlete_id, package=package, msgs=msgs, allow_plan=allow_plan, day=day)
    )
    prof_row = athletes.coach_profile(athlete_id) if athlete_id is not None else None
    is_v2 = bool(prof_row and prof_row.get("schema_version", 1) >= 2)
    return _knowledge.render(chosen, is_v2_profile=is_v2)


def form(item: dict) -> str:
    """Full notes for rides, runs and hikes, and walks of 6 km or 90 minutes; short otherwise (v1 form_for)."""
    if item["sport"] in FULL_SPORTS:
        return "full"
    long_walk = (item.get("distance_m") or 0) >= LONG_WALK_M or (item.get("timer_s") or 0) >= LONG_WALK_S
    return "full" if item["sport"] == "walking" and long_walk else "short"


def athlete_part(athlete_id: int, day: date) -> dict:
    values = athletes.values_on(athlete_id, day)
    return {
        "coach_settings": athletes.coach_settings(athlete_id),
        "coach_profile": athletes.compact_coach_profile(athlete_id),
        "values": values,
        "ride_settings": athletes.settings_on(athlete_id, day),
    }


def _hr_check(athlete_id: int, activity_id: int) -> dict | None:
    """Heart rate ran high for the power on an easy or steady ride, and what the athlete said about it."""
    check = analysis.hr_check(athlete_id, activity_id)
    if check is None:
        return None
    return {"hr_share_z3_up": round(check.hr_share, 2), "power_share_z3_up": round(check.power_share, 2),
            "athlete_said": check.note}  # fmt: skip


def sources(athlete_id: int, activity_id: int) -> dict:
    """What a note rests on; when any of it changes the note is out of date (D3 section 2, annex C.15.2)."""
    given = activities.get_input(athlete_id, activity_id)
    found = analysis.bundle(athlete_id, activity_id)
    return {"label": given.get("label"), "notes": given.get("notes") or None, "rpe": given.get("rpe"),
            "feel": given.get("feel"), "check_note": given.get("check_note"),
            "processing_version": found[0]["processing_version"] if found else None}  # fmt: skip


def _notes(athlete_id: int, item: dict | None) -> tuple[list[dict], list[dict]]:
    """The last notes on this sport and the last question threads on other activities since profile_start."""
    cutoff = athletes.profile_start(athlete_id)
    notes, asked = [], []
    for t in _store.threads(athlete_id):
        other = activities.get(athlete_id, t["activity_id"])
        if other is None or (item and (other["id"] == item["id"] or other["start_utc"] >= item["start_utc"])):
            continue
        msgs = _store.messages(athlete_id, t["id"])
        if cutoff:
            msgs = [m for m in msgs if m["created_utc"] >= cutoff]
        if not msgs:
            continue
        last_note = next((m for m in reversed(msgs) if m["kind"] == "note"), None)
        if last_note and (item is None or other["sport"] == item["sport"]) and len(notes) < _parts.RECENT_NOTES:
            body = last_note["body"] or {}
            notes.append({"date": other["local_date"], "headline": body.get("headline"),
                          "sections": [s["title"] for s in body.get("sections", [])]})  # fmt: skip
        pairs = [{"asked": m["text"], "said": m["body"]} for m in msgs if m["kind"] in ("question", "answer")]
        if pairs and len(asked) < _parts.RECENT_THREADS:
            asked.append({"date": other["local_date"], "conversation": pairs})
    return notes, asked


def _tables(bundle: dict) -> list[str]:
    tables = []
    if (bundle.get("cycling") or {}).get("efforts"):
        tables.append("efforts")
    if ((bundle.get("session") or {}).get("num_laps") or 0) > 1:
        tables.append("laps")
    if (bundle.get("execution") or {}).get("steps"):
        tables.append("workout_steps")
    return tables


def activity_package(athlete_id: int, item: dict) -> dict:
    day = date.fromisoformat(item["local_date"])
    bundle = analysis.bundle(athlete_id, item["id"])[0]
    given = activities.get_input(athlete_id, item["id"])
    full = form(item) == "full"
    settings = athletes.coach_settings(athlete_id)
    morning = _parts.mornings(athlete_id, day)
    notes, asked = _notes(athlete_id, item)
    return {
        "activity": {
            "title": item.get("name") or item["sport"],
            "sport": item["sport"],
            "sub_sport": item.get("sub_sport"),
            "date": item["local_date"],
            "start": item.get("start_local"),
            "indoor": bool(item.get("indoor")),
            "form": "full" if full else "short",
            "workout_name": item.get("workout_name"),
            "timer_s": item.get("timer_s"),
            "distance_m": item.get("distance_m"),
            "ascent_m": item.get("ascent_m"),
        },  # fmt: skip
        "ride": _parts.ride(bundle, full),
        "laps": _parts.laps(item) if full else [],
        "log": {
            "set_out_to_do": activities.LABEL_NAMES.get(given.get("label")),  # the athlete's intent (JP 11 Dec)
            "kind_from_data": analysis.kind(athlete_id, item["id"]),  # what the ride data shows it was
            "notes": given.get("notes"),
            "rpe": given.get("rpe"),
            "rpe_source": given.get("rpe_source"),
            "feel": activities.feel_name(given.get("feel")),  # the word, as v1 sent it ("Feel Weak"), not 0-100
            "feel_source": given.get("feel_source"),
            "hr_check": _hr_check(athlete_id, item["id"]),
        },  # fmt: skip
        "rules": {
            "max_sections": MAX_SECTIONS[settings["detail"]] if full else 0,
            "input_level": settings["input_level"],
            "encouragement": settings["encouragement"],
            "tables": _tables(bundle) if full else [],
            "conditions_table": full and bool(morning["days"]),
        },  # fmt: skip
        "morning": morning,
        "day": trends.day(athlete_id, day),
        "load": _parts.load(athlete_id, day),
        "comparable": _parts.comparable(athlete_id, item),
        "same_workout": _parts.same_workout(athlete_id, item),
        "history": _history.history(athlete_id, item),
        "profile": _parts.profile(athlete_id, day),
        "recent_notes": notes,
        "recent_threads": asked,
    }


def general_package(athlete_id: int, day: date) -> dict:
    """Coach chat and the first-login chat: the athlete's state on a day, no activity part (D3 7.1 step 6)."""
    notes, _ = _notes(athlete_id, None)
    prof_row = athletes.coach_profile(athlete_id)
    is_v2 = bool(prof_row and prof_row.get("schema_version", 1) >= 2)
    return {
        "date": day.isoformat(),
        "break_kinds": list(trends.BREAK_KINDS),
        "morning": _parts.mornings(athlete_id, day),
        "day": trends.day(athlete_id, day),
        "load": _parts.load(athlete_id, day),
        "latest": _parts.latest(athlete_id, day),
        "profile": _parts.profile(athlete_id, day),
        "recent_notes": notes,
        "sections": list(athletes.V2_SECTIONS) if is_v2 else athletes.SECTIONS,
    }


def today(athlete_id: int) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def render(part: str, value) -> str:
    return json.dumps({part: value}, ensure_ascii=False, separators=(",", ":"), default=str)


def _card(m: dict) -> dict | None:
    if m.get("role") != "coach":
        return None
    found = m.get("actions") or []
    if not found:
        return None
    a = found[-1]
    return {"kind": a["kind"], "summary": a["summary"], "status": a["status"]}


def conversation(msgs: list[dict]) -> list[dict]:
    """The thread so far as the coach reads it: who said what, with what each question would change."""
    out = []
    for m in msgs:
        item = {"from": m["role"], "kind": m["kind"], "text": m["text"],
                **({"detail": m["body"]} if m["body"] else {}), "date": m["created_utc"][:10]}  # fmt: skip
        card = _card(m)
        if card is not None:
            item["card"] = card
        out.append(item)
    return out


def request(athlete_id: int, day: date, package: dict, msgs: list[dict], stage: str) -> tuple[list[dict], str]:
    """The user content blocks of one call, and the cached text that was sent (stored as the package)."""
    athlete_text, package_text = render("athlete", athlete_part(athlete_id, day)), render("package", package)
    content = [
        {"type": "text", "text": athlete_text, "cache_control": CACHED},
        {"type": "text", "text": package_text, "cache_control": CACHED},
        {"type": "text", "text": render("conversation", {"messages": conversation(msgs), "stage": stage})},
    ]
    return content, athlete_text + "\n" + package_text
