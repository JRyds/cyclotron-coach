"""Form parsing, validation, migration warnings, and away-break syncing for v2 Onboarding and Settings."""

import math
import re
from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.trends import api as trends


def _row_nums(form: dict, prefix: str) -> list[int]:
    found = (re.match(rf"{prefix}(\d+)_", k) for k in form)
    return sorted({int(m.group(1)) for m in found if m})


def _int_or_none(raw: str) -> int | None:
    s = raw.strip()
    if not s:
        return None
    return int(s)


def parse_week(form: dict) -> tuple[dict, list[str]]:
    errors: list[str] = []
    days: dict[str, int | None] = {}
    for d in athletes.DAYS:
        if form.get(f"day_{d}") == "1":
            raw_min = (form.get(f"min_{d}") or "").strip()
            try:
                mins = int(raw_min)
            except ValueError:
                mins = None
            if mins not in athletes.DAY_MINUTES:
                errors.append(f"Choose how much time you have on {d}.")
            days[d] = mins
    if not days:
        errors.append("Choose at least one day you can usually ride.")
    trainer = (form.get("trainer") or "").strip() or None
    if trainer is not None and trainer not in athletes.TRAINERS:
        errors.append("Choose a valid indoor trainer option.")
    trainer_other = (form.get("trainer_other") or "").strip()
    if trainer == "other":
        if not trainer_other:
            errors.append("Tell us which indoor trainer you use.")
        elif len(trainer_other) > 40:
            errors.append("Trainer name must be 40 characters or fewer.")
    else:
        trainer_other = ""
    erg = {"yes": True, "no": False}.get(form.get("erg", "")) if trainer == "smart_trainer" else None
    data = {"days": days, "trainer": trainer, "trainer_other": trainer_other, "erg": erg}
    return data, errors


def parse_other_sessions(form: dict) -> tuple[dict, list[str]]:
    errors, sessions, seen = [], [], set()
    for n in _row_nums(form, "other"):
        act = (form.get(f"other{n}_activity") or "").strip()
        if not act:
            continue
        if act not in athletes.OTHER_ACTIVITIES:
            errors.append(f"Row {n + 1}: choose a valid activity.")
            continue
        if act in seen:
            errors.append("Each kind of regular session can only be listed once.")
        seen.add(act)
        name = (form.get(f"other{n}_name") or "").strip() if act == "other" else ""
        if act == "other" and not name:
            errors.append("Tell us which other activity you do.")
        elif len(name) > 40:
            errors.append("Other activity name must be 40 characters or fewer.")
        try:
            times = int(form.get(f"other{n}_times") or "1")
        except ValueError:
            times = 0
        if not (1 <= times <= 7):
            errors.append("Times a week must be between 1 and 7.")
        days = [d for d in athletes.DAYS if form.get(f"other{n}_day_{d}") == "1"]
        if len(days) > times:
            errors.append("You ticked more usual days than times a week.")
        try:
            minutes = int(form.get(f"other{n}_minutes") or "30")
        except ValueError:
            minutes = 0
        if minutes not in athletes.SESSION_MINUTES:
            errors.append("Choose a valid session length.")
        legs = (form.get(f"other{n}_legs") or "").strip() or None
        if act in athletes.LEG_ACTIVITIES:
            if legs not in athletes.LEG_FATIGUE:
                errors.append(f"Say whether {act} tires your legs.")
        else:
            legs = None
        sessions.append({"activity": act, "name": name, "times": times, "days": days, "minutes": minutes, "legs": legs})
    if len(sessions) > 6:
        errors.append("You can list at most 6 regular sessions.")
    return {"sessions": sessions}, errors


def parse_away(form: dict, today: date, existing_starts: set[str] | None = None) -> tuple[dict, list[str]]:
    errors, ranges = [], []
    allowed_past_starts = existing_starts or set()
    for n in _row_nums(form, "away"):
        raw_from = (form.get(f"away{n}_from") or "").strip()
        raw_to = (form.get(f"away{n}_to") or "").strip()
        if not raw_from and not raw_to:
            continue
        kind = (form.get(f"away{n}_kind") or "holiday").strip()
        if kind not in athletes.AWAY_KINDS:
            errors.append("Choose a valid reason for days away.")
        f_date = t_date = None
        try:
            f_date = date.fromisoformat(raw_from)
        except ValueError:
            errors.append("Enter a valid From date for days away.")
        try:
            t_date = date.fromisoformat(raw_to)
        except ValueError:
            errors.append("Enter a valid To date for days away.")
        if f_date and f_date < today and raw_from not in allowed_past_starts:
            errors.append("Days away From date must be today or later.")
        if f_date and t_date:
            if t_date < f_date:
                errors.append("Days away To date must be on or after the From date.")
            elif (t_date - f_date).days > 60:
                errors.append("Each away range can be at most 60 days.")
        ranges.append({"from_date": raw_from, "to_date": raw_to, "kind": kind})
    if len(ranges) > 5:
        errors.append("You can list at most 5 away ranges.")
    return {"ranges": ranges}, errors


def parse_goals(form: dict, today: date) -> tuple[dict, list[str]]:
    if form.get("maintenance") == "1":
        return {"maintenance": True, "goals": []}, []
    errors, goals = [], []
    main_pick = (form.get("goal_main") or "").strip()
    for n in _row_nums(form, "goal"):
        kind = (form.get(f"goal{n}_kind") or "").strip()
        if not kind:
            continue
        if kind not in ("metric", "event"):
            errors.append("Choose whether each goal is a figure or an event.")
            continue
        by_raw = (form.get(f"goal{n}_by") or "").strip()
        try:
            by_date = date.fromisoformat(by_raw)
            if by_date <= today:
                errors.append("Each goal date must be after today.")
        except ValueError:
            errors.append("Every goal needs a target date.")
        is_main = main_pick == str(n)
        if kind == "metric":
            measure = (form.get(f"goal{n}_measure") or "").strip() or None
            if measure not in athletes.POWER_MEASURES:
                errors.append("Choose which power figure this goal targets.")
            try:
                tv = float((form.get(f"goal{n}_target_value") or "").strip())
                tv = int(tv) if math.isfinite(tv) and tv.is_integer() else (tv if math.isfinite(tv) else None)
            except ValueError:
                tv = None
            if tv is None or not (30 <= tv <= 600):
                errors.append("Target power must be between 30 and 600 W.")
            goals.append({"kind": "metric", "measure": measure, "target_value": tv, "event_name": "",
                          "event_type": None, "days": None, "distance_km": None, "climbing_m": None,
                          "by": by_raw, "main": is_main})  # fmt: skip
        else:
            ename = (form.get(f"goal{n}_event_name") or "").strip()
            if not ename:
                errors.append("Enter an event name.")
            elif len(ename) > 60:
                errors.append("Event name must be 60 characters or fewer.")
            etype = (form.get(f"goal{n}_event_type") or "").strip() or None
            if etype not in athletes.EVENT_TYPES:
                errors.append("Choose a valid event type.")
            days = dist = climb = None
            if etype == "multi_day":
                try:
                    days = _int_or_none(form.get(f"goal{n}_days") or "")
                except ValueError:
                    days = None
                if days is None or not (2 <= days <= 30):
                    errors.append("Multi-day events need a number of days between 2 and 30.")
            try:
                dist = _int_or_none(form.get(f"goal{n}_distance_km") or "")
                if dist is not None and not (1 <= dist <= 10000):
                    errors.append("Distance must be between 1 and 10,000 km.")
            except ValueError:
                errors.append("Distance must be a whole number of km.")
            try:
                climb = _int_or_none(form.get(f"goal{n}_climbing_m") or "")
                if climb is not None and not (0 <= climb <= 20000):
                    errors.append("Climbing must be between 0 and 20,000 m.")
            except ValueError:
                errors.append("Climbing must be a whole number of metres.")
            goals.append({"kind": "event", "measure": None, "target_value": None, "event_name": ename,
                          "event_type": etype, "days": days, "distance_km": dist, "climbing_m": climb,
                          "by": by_raw, "main": is_main})  # fmt: skip
    if not goals:
        errors.append("Add at least one goal, or tick Maintenance.")
    elif len(goals) > 3:
        errors.append("You can set at most 3 goals.")
    elif sum(1 for g in goals if g["main"]) != 1:
        if len(goals) == 1 and not main_pick:
            goals[0]["main"] = True
        else:
            errors.append("Choose exactly one Main goal.")
    return {"maintenance": False, "goals": goals}, errors


def parse_injuries(form: dict) -> tuple[dict, list[str]]:
    errors: list[str] = []
    has = (form.get("has_injury") or "").strip()
    if has not in ("yes", "no"):
        return {"has_injury": None, "injuries": []}, ["Answer whether any current injury or pain affects your riding."]
    if has == "no":
        return {"has_injury": False, "injuries": []}, []
    items = []
    for n in _row_nums(form, "inj"):
        area = (form.get(f"inj{n}_area") or "").strip()
        if not area:
            continue
        if area not in athletes.INJURY_AREAS:
            errors.append("Choose where the injury is.")
            continue
        other = (form.get(f"inj{n}_area_other") or "").strip() if area == "other" else ""
        if area == "other" and not other:
            errors.append("Tell us where the injury is.")
        elif len(other) > 40:
            errors.append("Injury location must be 40 characters or fewer.")
        note = (form.get(f"inj{n}_note") or "").strip()
        if len(note) > 100:
            errors.append("Each injury note must be 100 characters or fewer.")
        items.append({"area": area, "area_other": other, "note": note})
    if not items:
        errors.append("Add at least one injury, or choose No.")
    elif len(items) > 5:
        errors.append("You can list at most 5 current injuries.")
    return {"has_injury": True, "injuries": items}, errors


def parse_preferences(form: dict) -> tuple[dict, dict, list[str]]:
    errors: list[str] = []
    cs = {k: (form.get(k) or "").strip() for k in ("input_level", "detail", "encouragement")}
    for k, val in cs.items():
        if val not in athletes.COACH_SETTINGS[k]:
            errors.append(f"Choose a valid option for {k.replace('_', ' ')}.")
    mix = (form.get("intensity_mix") or "").strip()
    if mix not in athletes.INTENSITY_MIXES:
        errors.append("Choose an intensity mix (or Not sure).")
    notes = (form.get("notes") or "").strip()
    if len(notes) > 500:
        errors.append(f"Notes must be 500 characters or fewer (currently {len(notes)}).")
    return {"intensity_mix": mix, "notes": notes}, cs, errors


def migration_warnings(sections: dict) -> list[str]:
    """Plain notices for a v1-migrated profile whose fields need updating on the next save."""
    notes = []
    wk = sections.get("week") or {}
    if any(m is None for m in (wk.get("days") or {}).values()):
        notes.append(
            "Your riding days were moved over from the old profile. Pick how much time you have on each day and save Your week."
        )
    pref_notes = (sections.get("preferences") or {}).get("notes") or ""
    if len(pref_notes) > 500:
        notes.append(
            f"Your old profile notes ({len(pref_notes)} characters) were kept whole; shorten them to 500 characters or fewer before saving How the coach works with you."
        )
    return notes


def sync_away_breaks(athlete_id: int, ranges: list[dict], today: date) -> None:
    """Keep future athlete-entered away ranges mirrored in training breaks for load charts."""
    trends.clear_future_away_breaks(athlete_id, today)
    for r in ranges:
        start, end = date.fromisoformat(r["from_date"]), date.fromisoformat(r["to_date"])
        if end < today:
            continue
        bkind = "other" if r.get("kind") == "other" else "training_break"
        trends.mark_break(athlete_id, start, end, bkind, f"Away ({r.get('kind', 'holiday')})")
