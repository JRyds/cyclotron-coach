"""Workout builder form parsing, validation, and draft actions (v1 routes/workouts.py)."""

import copy
import re

from starlette.datastructures import FormData

from cyclotron.calendar import api as calendar
from cyclotron.science import api as science

DURATIONS = {
    "time": "Time",
    "distance": "Distance",
    "lap_press": "Lap Button Press",
    "calories": "Calories",
    "hr": "Heart Rate",
    "power": "Power",
}
SLOTS = ("p", "s")
TARGET_FIELDS = ("kind", "pzone", "hzone", "plow", "phigh", "hlow", "hhigh", "clow", "chigh", "slow", "shigh")
STEP_FIELDS = (
    "type",
    "duration_kind",
    "duration",
    "distance",
    "kcal",
    "hr_cond",
    "hr_pct",
    "pw_cond",
    "pw_pct",
    "note",
    *(f"{slot}-{f}" for slot in SLOTS for f in TARGET_FIELDS),
)
BLANK_STEP = {"item": "step", **dict.fromkeys(STEP_FIELDS, ""), "hr_cond": "below", "pw_cond": "above"}
NEW_STEP = {
    **BLANK_STEP,
    "type": "active",
    "duration_kind": "time",
    "duration": "5:00",
    "p-kind": "open",
    "s-kind": "open",
}
NEW_RECOVER = {**NEW_STEP, "type": "recover", "duration": "2:00"}
ACTION = re.compile(r"^(save|add_step|add_repeat|add_in:\d+|(up|down|remove|copy):\d+(\.\d+)?)$")
CLOCK = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2})$")
DECIMAL = re.compile(r"^\d+(\.\d+)?$")


def _num(value) -> str:
    return "" if value is None else f"{value:g}" if isinstance(value, float) else str(value)


def _target_draft(slot: str, t: calendar.Target) -> dict:
    out = {f"{slot}-{f}": "" for f in TARGET_FIELDS}
    out[f"{slot}-kind"] = t.kind
    if t.kind == "power_zone":
        out[f"{slot}-pzone"] = str(t.zone)
    elif t.kind == "hr_zone":
        out[f"{slot}-hzone"] = str(t.zone)
    elif t.kind == "power_pct_ftp":
        out[f"{slot}-plow"], out[f"{slot}-phigh"] = str(t.low_pct), str(t.high_pct)
    elif t.kind == "hr_pct_max":
        out[f"{slot}-hlow"], out[f"{slot}-hhigh"] = str(t.low_pct), str(t.high_pct)
    elif t.kind == "cadence":
        out[f"{slot}-clow"], out[f"{slot}-chigh"] = str(t.low_rpm), str(t.high_rpm)
    elif t.kind == "speed":
        out[f"{slot}-slow"], out[f"{slot}-shigh"] = _num(t.low_kmh), _num(t.high_kmh)
    return out


def _step_draft(step: calendar.Step) -> dict:
    kind = step.duration_kind
    d = {**BLANK_STEP, "type": step.type, "note": step.note}
    d["duration_kind"] = "hr" if kind.startswith("hr_") else "power" if kind.startswith("power_") else kind
    if kind == "time":
        d["duration"] = science.clock(step.duration_s)
    elif kind == "distance":
        d["distance"] = f"{step.duration_m / 1000:g}"
    elif kind == "calories":
        d["kcal"] = str(step.duration_kcal)
    elif kind.startswith("hr_"):
        d["hr_cond"], d["hr_pct"] = kind.removeprefix("hr_"), str(step.duration_pct)
    elif kind.startswith("power_"):
        d["pw_cond"], d["pw_pct"] = kind.removeprefix("power_"), str(step.duration_pct)
    return {**d, **_target_draft("p", step.target), **_target_draft("s", step.secondary)}


def draft_from(workout: calendar.Workout) -> dict:
    """A stored workout as the builder form's draft."""
    items = []
    for item in workout.items:
        if isinstance(item, calendar.Step):
            items.append(_step_draft(item))
        else:
            items.append(
                {
                    "item": "repeat",
                    "count": str(item.count),
                    "skip": item.skip_last_recover,
                    "steps": [_step_draft(s) for s in item.steps],
                }
            )
    return {"name": workout.name, "notes": workout.notes, "intent": workout.intent or "", "items": items}


def _count(form: FormData, key: str, limit: int = 200) -> int:
    value = form.get(key, "0")
    return min(int(value), limit) if isinstance(value, str) and value.isdigit() else 0


def _read_step(form: FormData, prefix: str) -> dict:
    step = {"item": "step", **{k: str(form.get(f"{prefix}-{k}", "")) for k in STEP_FIELDS}}
    for key, default in (("hr_cond", "below"), ("pw_cond", "above"), ("p-kind", "open"), ("s-kind", "open")):
        step[key] = step[key] or default
    return step


def draft_from_form(form: FormData) -> dict:
    """The builder form's posted fields as a draft."""
    items = []
    for n in range(_count(form, "items")):
        prefix = f"i{n}"
        if form.get(f"{prefix}-item") == "repeat":
            items.append(
                {
                    "item": "repeat",
                    "count": str(form.get(f"{prefix}-count", "")),
                    "skip": form.get(f"{prefix}-skip") == "1",
                    "steps": [_read_step(form, f"{prefix}s{m}") for m in range(_count(form, f"{prefix}-steps"))],
                }
            )
        else:
            items.append(_read_step(form, prefix))
    return {
        "name": str(form.get("name", "")),
        "notes": str(form.get("notes", "")),
        "intent": str(form.get("intent", "")),
        "items": items,
    }


def _seconds(text: str) -> int | None:
    m = CLOCK.match(text.strip())
    if not m:
        return None
    hours, minutes, seconds = int(m.group(1) or 0), int(m.group(2)), int(m.group(3))
    if seconds > 59 or (m.group(1) and minutes > 59):
        return None
    return hours * 3600 + minutes * 60 + seconds


def whole(text: str) -> int | None:
    text = text.strip()
    return int(text) if text.isdigit() else None


def _decimal(text: str) -> float | None:
    text = text.strip().replace(",", ".")
    return float(text) if DECIMAL.match(text) else None


def _pair(d: dict, slot: str, low: str, high: str, read, where: str, problems: dict, what: str) -> tuple:
    a, b = read(d[f"{slot}-{low}"]), read(d[f"{slot}-{high}"])
    if a is None or b is None:
        problems.setdefault(where, []).append(f"Enter the range as two {what}.")
    return a, b


def _target_data(d: dict, slot: str, where: str, problems: dict) -> dict:
    kind = d[f"{slot}-kind"] if d[f"{slot}-kind"] in calendar.TARGET_KINDS else "open"
    target: dict = {"kind": kind}
    if kind == "power_zone":
        target["zone"] = whole(d[f"{slot}-pzone"])
    elif kind == "hr_zone":
        target["zone"] = whole(d[f"{slot}-hzone"])
    elif kind == "power_pct_ftp":
        target["low_pct"], target["high_pct"] = _pair(d, slot, "plow", "phigh", whole, where, problems, "whole numbers")
    elif kind == "hr_pct_max":
        target["low_pct"], target["high_pct"] = _pair(d, slot, "hlow", "hhigh", whole, where, problems, "whole numbers")
    elif kind == "cadence":
        target["low_rpm"], target["high_rpm"] = _pair(d, slot, "clow", "chigh", whole, where, problems, "whole numbers")
    elif kind == "speed":
        target["low_kmh"], target["high_kmh"] = _pair(d, slot, "slow", "shigh", _decimal, where, problems, "numbers")
    return target


def step_data(d: dict, where: str, problems: dict) -> dict:
    """Plain values for the model; only the fields the chosen duration and targets use are read."""
    ui = d["duration_kind"]
    kind = {"hr": f"hr_{d['hr_cond']}", "power": f"power_{d['pw_cond']}"}.get(ui, ui)
    data: dict = {"item": "step", "type": d["type"], "duration_kind": kind, "note": d["note"]}

    def problem(text: str) -> None:
        problems.setdefault(where, []).append(text)

    if ui == "time":
        data["duration_s"] = _seconds(d["duration"])
        if data["duration_s"] is None:
            problem("Enter the time as m:ss or h:mm:ss, for example 5:00.")
    elif ui == "distance":
        km = _decimal(d["distance"])
        data["duration_m"] = round(km * 1000) if km is not None else None
        if km is None:
            problem("Enter the distance in km, for example 5 or 2.5.")
    elif ui == "calories":
        data["duration_kcal"] = whole(d["kcal"])
        if data["duration_kcal"] is None:
            problem("Enter the calories as a whole number.")
    elif ui in ("hr", "power"):
        data["duration_pct"] = whole(d["hr_pct" if ui == "hr" else "pw_pct"])
        if data["duration_pct"] is None:
            problem(f"Enter the {'heart rate' if ui == 'hr' else 'power'} as a whole number.")
    data["target"] = _target_data(d, "p", where, problems)
    data["secondary"] = _target_data(d, "s", where, problems)
    return data


def check(draft: dict, erg: bool) -> tuple[calendar.Workout | None, dict[str, list[str]]]:
    """The draft as a workout, or the problems keyed by where they are: 'workout', 'i2', 'i3s1'."""
    problems: dict[str, list[str]] = {}
    items = []
    for n, item in enumerate(draft["items"]):
        if item["item"] == "repeat":
            items.append(
                {
                    "item": "repeat",
                    "count": whole(item["count"]),
                    "skip_last_recover": item["skip"],
                    "steps": [step_data(s, f"i{n}s{m}", problems) for m, s in enumerate(item["steps"])],
                }
            )
            if items[-1]["count"] is None:
                problems.setdefault(f"i{n}", []).append("Enter how many times, from 2 to 99.")
        else:
            items.append(step_data(item, f"i{n}", problems))
    data = {"name": draft["name"], "notes": draft["notes"], "intent": draft["intent"] or None, "items": items}
    workout, errors, rule_problems = calendar.validate(data, erg)
    for e in errors:
        loc = e["loc"]
        if len(loc) >= 2 and loc[0] == "items" and isinstance(loc[1], int):
            where = f"i{loc[1]}"
            if len(loc) >= 5 and loc[3] == "steps" and isinstance(loc[4], int):
                where += f"s{loc[4]}"
        else:
            where = "workout"
        text = e["msg"].removeprefix("Value error, ")
        if e["type"] == "missing" or e["type"].endswith("_type"):
            continue
        if loc and loc[0] == "name":
            text = "Give the workout a name of up to 80 characters."
        elif loc and loc[0] == "items" and len(loc) == 1:
            text = "Add at least one step."
        if text not in problems.get(where, []):
            problems.setdefault(where, []).append(text)
    for p in rule_problems:
        where = f"i{p.item}" if p.step is None else f"i{p.item}s{p.step}"
        problems.setdefault(where, []).append(p.message)
    return (workout if not problems else None), problems


def apply(draft: dict, action: str) -> None:
    """Apply a builder button's change to the draft: add, move, copy or remove a step or repeat."""
    items = draft["items"]
    if action == "add_step":
        items.append(dict(NEW_STEP))
        return
    if action == "add_repeat":
        items.append({"item": "repeat", "count": "2", "skip": False, "steps": [dict(NEW_STEP), dict(NEW_RECOVER)]})
        return
    verb, _, path = action.partition(":")
    parts = [int(p) for p in path.split(".")]
    if not 0 <= parts[0] < len(items):
        return
    if verb == "add_in":
        if items[parts[0]]["item"] == "repeat":
            items[parts[0]]["steps"].append(dict(NEW_STEP))
        return
    if len(parts) == 2:
        if items[parts[0]]["item"] != "repeat":
            return
        container, index = items[parts[0]]["steps"], parts[1]
    else:
        container, index = items, parts[0]
    if not 0 <= index < len(container):
        return
    if verb == "remove":
        container.pop(index)
        if len(parts) == 2 and not container:
            items.pop(parts[0])
    elif verb == "copy":
        container.insert(index + 1, copy.deepcopy(container[index]))
    elif verb == "up" and index > 0:
        container[index - 1], container[index] = container[index], container[index - 1]
    elif verb == "down" and index < len(container) - 1:
        container[index + 1], container[index] = container[index], container[index + 1]
