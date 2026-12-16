"""Reply checks in Python before anything is saved (annex C.15.1, E.21; D3 section 7.1 step 4).

A failing reply saves nothing and the call is retried once (D3 Choice; v1 refused it and stopped).
"""

import re
from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach._schema import ACTION_KINDS, GROUPS, MAX_QUESTIONS, TABLES, Action, Check, Note, Reply
from cyclotron.science import api as science
from cyclotron.trends import api as trends

LOOKING_AHEAD_LEVELS = ("questions", "suggestions")  # v1 coach_notes.LOOKING_AHEAD_LEVELS
PLAN_ON = True  # switched on in M3 slice 5


def paths(value, prefix: str = "") -> set[str]:
    """Every dotted path a figure can be cited by: each key and list position, down to the values."""
    out = {prefix} if prefix else set()
    if isinstance(value, dict):
        for k, v in value.items():
            out |= paths(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(value, list | tuple):
        for n, v in enumerate(value):
            out |= paths(v, f"{prefix}.{n}" if prefix else str(n))
    return out


def _choice(value: str | None, options: tuple[str, ...]) -> str | None:
    """The option in its own spelling, matched without regard to case; None when it isn't one."""
    return next((o for o in options if value is not None and o.lower() == value.strip().lower()), None)


def cited_path(key: str) -> str:
    """A cited figure as a plain dotted path: the part's own name in front and [n] list positions allowed."""
    key = re.sub(r"\[(\d+)\]", r".\1", key.strip().strip("`"))
    for part in ("athlete.", "package."):
        if key.startswith(part):
            key = key[len(part) :]
    return key


def _figures(where: str, cited: list[str], known: set[str]) -> list[str]:
    unknown = [k for k in cited if cited_path(k) not in known]
    return [f"{where} cites figures that weren't sent: {', '.join(unknown)}"] if unknown else []


def _section(name: str) -> str:
    """A profile section named nearly right (any case, spaces or hyphens, or its heading) as its key."""
    key = re.sub(r"[\s-]+", "_", str(name).strip().lower())
    by_heading = {heading.lower(): k for k, heading in athletes.SECTIONS.items()}
    return key if key in athletes.SECTIONS else by_heading.get(str(name).strip().lower(), name)


def _test_plan(raw_date: str | date, raw_workout: dict, today: date) -> dict:
    test_day = date.fromisoformat(raw_date) if isinstance(raw_date, str) else raw_date
    _, win_end = calendar.window(today)
    return {
        "window_from": test_day.isoformat(),
        "window_to": max(test_day, win_end).isoformat(),
        "workouts": {"T": raw_workout},
        "changes": [{"kind": "add", "date": test_day.isoformat(), "workout": "T"}],
        "own_sessions": [],
    }


def action(
    a: Action | None,
    athlete_id: int | None = None,
    today: date | None = None,
    package: dict | None = None,
    known: set[str] | None = None,
) -> list[str]:
    if a is None:
        return []
    kind = _choice(a.kind, ACTION_KINDS)
    if kind is None:
        return [f"unknown action {a.kind!r}"]
    a.kind, c = kind, a.content
    try:
        if kind == "coach_profile":
            c = a.content = {_section(k): v for k, v in (c or {}).items()}
            wrong = [k for k in c if k not in athletes.SECTIONS]
            if not c or wrong:
                return [f"profile sections {', '.join(wrong) or '(none)'} aren't among {', '.join(athletes.SECTIONS)}"]
            for section, value in c.items():
                athletes.check_section(section, value)
        elif kind == "test":
            if not (c.get("test") and c.get("how")):
                return ["a test action needs test and how"]
            has_date, has_workout = c.get("date") is not None, c.get("workout") is not None
            if has_date != has_workout:
                return ["a dated test action needs both date and workout"]
            if has_date and has_workout:
                if athlete_id is not None and today is not None:
                    res = calendar.preview(athlete_id, _test_plan(c["date"], c["workout"], today), today)
                    if res.problems:
                        return res.problems
                else:
                    date.fromisoformat(c["date"]) if isinstance(c["date"], str) else c["date"]
                    workout = calendar.Workout.model_validate(c["workout"])
                    probs = calendar.check_workout(workout, erg_on=False)
                    if probs:
                        return [p.message for p in probs]
        elif kind == "intensity_mix" and c.get("mix") not in science.MIXES:
            return [f"intensity mix {c.get('mix')!r} isn't one of {', '.join(science.MIXES)}"]
        elif kind == "break":
            if c.get("kind") not in trends.BREAK_KINDS or date.fromisoformat(c["end"]) < date.fromisoformat(c["start"]):
                return ["a break needs a known kind and start on or before end"]
        elif kind == "plan":
            if not PLAN_ON:
                return ["plan cards are not switched on yet"]
            if athlete_id is None or today is None or package is None or known is None:
                return ["plan card cannot be checked without athlete, date and package"]
            if "plan" not in package:
                return ["a plan card can only be offered when the plan section was sent"]
            from cyclotron.coach import _plan_checks

            plan_today = date.fromisoformat(package["plan"]["window"]["from"])
            _, probs = _plan_checks.check_plan(athlete_id, c, package, known, plan_today)
            if probs:
                return probs
    except (ValueError, KeyError, TypeError) as exc:
        return [f"{kind} action doesn't fit: {exc}"]
    return []


def note(
    n: Note,
    package: dict,
    known: set[str],
    athlete_id: int | None = None,
    today: date | None = None,
) -> list[str]:
    """What's wrong with a note against the package it was written from (v1 coach_notes.problems)."""
    out, rules = [], package["rules"]
    if package["activity"]["form"] == "short":
        if n.summary or n.sections or n.conditions or n.looking_ahead:
            out.append("a short note has only a headline and opening")
    else:
        if not n.summary or not n.conditions:
            out.append("a full note needs a summary and conditions")
        if not 1 <= len(n.sections) <= rules["max_sections"]:
            out.append(f"a full note has 1 to {rules['max_sections']} sections, not {len(n.sections)}")
    if n.looking_ahead and rules["input_level"] not in LOOKING_AHEAD_LEVELS:
        out.append("looking ahead only at the questions or suggestions level")
    for s in n.sections:
        group = _choice(s.group, GROUPS)
        if group is None:
            out.append(f"section '{s.title}' has an unknown group {s.group!r}")
        s.group = group or s.group
        if s.table is not None:
            table = _choice(s.table, TABLES)
            if table not in rules["tables"]:
                out.append(f"section '{s.title}' places a table that isn't there: {s.table}")
            s.table = table
        out += _figures(f"section '{s.title}'", s.figures, known)
    return out + action(n.action, athlete_id, today, package, known)


def check(
    c: Check,
    package: dict,
    known: set[str],
    athlete_id: int | None = None,
    today: date | None = None,
) -> list[str]:
    if (c.questions is None) == (c.note is None):
        return ["a check holds either questions or the note"]
    if c.questions is not None and not 1 <= len(c.questions) <= MAX_QUESTIONS:
        return [f"1 to {MAX_QUESTIONS} questions, not {len(c.questions)}"]
    return note(c.note, package, known, athlete_id, today) if c.note else []


def reply(
    r: Reply,
    package: dict,
    known: set[str],
    stage: str,
    athlete_id: int | None = None,
    today: date | None = None,
) -> list[str]:
    out = _figures("the reply", r.figures, known)
    if r.note is not None:
        out += (
            note(r.note, package, known, athlete_id, today)
            if stage == "reply"
            else ["a note only comes with a reply on an activity"]
        )
    return out + action(r.action, athlete_id, today, package, known)
