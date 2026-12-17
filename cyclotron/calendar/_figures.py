"""Workout figures, formatting, and step chart bars (v1 workouts.py, science.pct_of, decision 1)."""

from dataclasses import dataclass
from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar._check_steps import Step, Workout
from cyclotron.calendar._check_targets import Target
from cyclotron.calendar._limits import CHART_OPEN_S, DURATION_KINDS, POWER_ZONES, STEP_TYPES, TARGET_KINDS, Z7_CEILING_W
from cyclotron.science import api as science


def flat_steps(workout: Workout) -> list[tuple[Step, int | None, int]]:
    """Every step in the order ridden: (step, repeat item index or None, pass number from 1)."""
    out = []
    for i, item in enumerate(workout.items):
        if isinstance(item, Step):
            out.append((item, None, 1))
            continue
        for n in range(1, item.count + 1):
            last_pass = n == item.count
            for k, step in enumerate(item.steps):
                if last_pass and item.skip_last_recover and k == len(item.steps) - 1:
                    continue
                out.append((step, i, n))
    return out


def total_time(workout: Workout) -> tuple[int, int]:
    """Planned seconds of the timed steps, and how many steps have no fixed time."""
    seconds = open_steps = 0
    for step, _, _ in flat_steps(workout):
        if step.duration_kind == "time":
            seconds += step.duration_s
        else:
            open_steps += 1
    return seconds, open_steps


def planned_seconds(workout: Workout) -> int:
    """Sum of timed intervals in seconds (JP decision 1, 16 Dec)."""
    return total_time(workout)[0]


def duration_text(workout: Workout) -> str:
    """A workout's total time, marked when some steps are open-ended."""
    seconds, open_steps = total_time(workout)
    if not open_steps:
        return science.clock(seconds)
    only_lap = all(s.duration_kind in ("time", "lap_press") for s, _, _ in flat_steps(workout))
    noun = "lap button step" if only_lap else "untimed step"
    extra = f"1 {noun}" if open_steps == 1 else f"{open_steps} {noun}s"
    return f"{science.clock(seconds)} + {extra}" if seconds else extra


def absolute(target: Target, ftp: int | None, max_hr: int | None) -> tuple[int, int] | None:
    """The target in watts or bpm from the athlete's figures; None for No Target or a missing figure."""
    if target.kind == "power_zone":
        low, high = science.power_range(target.zone, ftp)
        return None if low is None else (low, high if high is not None else Z7_CEILING_W)
    if target.kind == "hr_zone":
        low, high = science.hr_range(target.zone, max_hr)
        return None if low is None else (low, high)
    if target.kind == "power_pct_ftp":
        return None if not ftp else (science.pct_of(ftp, target.low_pct), science.pct_of(ftp, target.high_pct))
    if target.kind == "hr_pct_max":
        return None if not max_hr else (science.pct_of(max_hr, target.low_pct), science.pct_of(max_hr, target.high_pct))
    return None


def duration_absolute(step: Step, ftp: int | None, max_hr: int | None) -> int | None:
    """A Heart Rate or Power duration in bpm or watts from the athlete's figures."""
    if step.duration_kind in ("hr_below", "hr_above"):
        return science.pct_of(max_hr, step.duration_pct) if max_hr else None
    if step.duration_kind in ("power_below", "power_above"):
        return science.pct_of(ftp, step.duration_pct) if ftp else None
    return None


def step_duration_text(step: Step, ftp: int | None = None, max_hr: int | None = None) -> str:
    """Connect's wording for a step's length."""
    kind = step.duration_kind
    if kind == "time":
        return science.clock(step.duration_s)
    if kind == "lap_press":
        return DURATION_KINDS[kind]
    if kind == "distance":
        km = step.duration_m / 1000
        return f"{km:g} km" if step.duration_m >= 1000 else f"{step.duration_m} m"
    if kind == "calories":
        return f"{step.duration_kcal} kcal"
    power = kind.startswith("power")
    of, unit = ("FTP", "W") if power else ("max HR", "bpm")
    value = duration_absolute(step, ftp, max_hr)
    figure = f" ({value} {unit})" if value is not None else ""
    return f"{DURATION_KINDS[kind]} {step.duration_pct}% {of}{figure}"


def target_text(target: Target, ftp: int | None, max_hr: int | None) -> str:
    """Connect's wording with CycloTron's figures and the zone's name."""
    if target.kind == "open":
        return "No Target"
    if target.kind == "cadence":
        return f"Bike Cadence {target.low_rpm}-{target.high_rpm} rpm"
    if target.kind == "speed":
        return f"Speed {target.low_kmh:g}-{target.high_kmh:g} km/h"
    unit = "W" if target.is_power else "bpm"
    if target.kind in ("power_zone", "hr_zone"):
        names = science.POWER_NAMES if target.kind == "power_zone" else science.HR_NAMES
        label = f"{TARGET_KINDS[target.kind]} {target.zone} {names[target.zone - 1]}"
    else:
        of = "FTP" if target.is_power else "max HR"
        label = f"{TARGET_KINDS[target.kind]} {target.low_pct}-{target.high_pct}% {of}"
    values = absolute(target, ftp, max_hr)
    if values is None:
        figure = "FTP" if target.is_power else "max heart rate"
        return f"{label} (set your {figure} in Settings to see {unit})"
    if target.kind == "power_zone" and target.zone == POWER_ZONES:
        return f"{label} (above {values[0] - 1} W)"
    return f"{label} ({values[0]}-{values[1]} {unit})"


def workout_figures(athlete_id: int, workout: Workout, day: date | None = None) -> dict:
    """Athlete's FTP and max HR on a day plus each step's targets resolved to watts and bpm."""
    vals = athletes.values_on(athlete_id, day)
    ftp = round(vals["ftp"]["value"]) if vals.get("ftp") else None
    max_hr = round(vals["max_hr"]["value"]) if vals.get("max_hr") else None

    def one(step: Step) -> dict:
        return {
            "type": STEP_TYPES[step.type],
            "step_type": step.type,
            "duration": step_duration_text(step, ftp, max_hr),
            "duration_abs": duration_absolute(step, ftp, max_hr),
            "target": target_text(step.target, ftp, max_hr),
            "target_abs": absolute(step.target, ftp, max_hr),
            "secondary": target_text(step.secondary, ftp, max_hr) if step.secondary.is_range else None,
            "secondary_abs": absolute(step.secondary, ftp, max_hr) if step.secondary.is_range else None,
            "note": step.note,
        }

    items = []
    for item in workout.items:
        if isinstance(item, Step):
            items.append({"item": "step", **one(item)})
        else:
            items.append(
                {
                    "item": "repeat",
                    "count": item.count,
                    "skip": item.skip_last_recover,
                    "steps": [one(s) for s in item.steps],
                }
            )
    return {"ftp": ftp, "max_hr": max_hr, "steps": items}


@dataclass
class Bar:
    """One bar of a workout's profile chart."""

    x_pct: float
    width_pct: float
    height_pct: float
    step_type: str
    label: str
    no_target: bool = False


def _height(target: Target) -> float:
    if target.is_power:
        if target.kind == "power_zone":
            level = target.zone
        else:
            mid = (target.low_pct + target.high_pct) / 2
            level = 1 + sum(1 for edge in science.POWER_PERCENTS if mid >= edge)
        return level / science.POWER_ZONES * 100
    if target.is_hr:
        if target.kind == "hr_zone":
            level = target.zone
        else:
            mid = (target.low_pct + target.high_pct) / 2
            level = 1 + sum(1 for edge in science.HR_PERCENTS[1:] if mid >= edge)
        return level / science.HR_ZONES * 100
    return 1 / science.POWER_ZONES * 100


def chart(workout: Workout) -> list[Bar]:
    """One bar per step as ridden: width by time (untimed steps CHART_OPEN_S), height by power or HR zone."""
    flat = flat_steps(workout)
    widths = [s.duration_s if s.duration_kind == "time" else CHART_OPEN_S for s, _, _ in flat]
    total = sum(widths) or 1
    out, x = [], 0.0
    for (step, _, _), w in zip(flat, widths, strict=True):
        width = w / total * 100
        length = step_duration_text(step)
        chosen = next((t for t in step.targets if t.is_power or t.is_hr), step.target)
        out.append(
            Bar(
                round(x, 3),
                round(width, 3),
                round(_height(chosen), 1),
                step.type,
                f"{STEP_TYPES[step.type]}, {length}",
                no_target=not step.targets,
            )
        )
        x += width
    return out
