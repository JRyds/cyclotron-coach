"""Execution score for structured workouts, and the completion line for ERG rides (docs/archive/ACTIVITY_DESIGN.md 3a, 9.3).

Pure maths on plain data: no database or web code. Cycling sessions only; processing.py calls it when the
session's file holds a workout.

- Only laps that carry a workout step (`wkt_step_index`) of an active or interval step count. Warm-up,
  cool-down, rest and recovery are left out.
- Score per step: share of the step's timer seconds, after the spin-up allowance, with 3-second power (or
  heart rate) inside the step's target range. Workout score: the steps' scores weighted by counted seconds.
- Targets follow Garmin's profile: a custom power value up to 1000 is % of FTP, above 1000 is watts plus 1000;
  a custom heart rate value up to 100 is % of max HR, above 100 is bpm plus 100; a zone target uses that zone
  of CycloTron's zones (app/zones.py): a reading is inside when it is in that zone, so a 3-second average between
  two whole watts still has one zone. Targets in % need the athlete's FTP or max HR for the day.
- ERG: no score (the trainer holds the power). Completion = timer time of the laps on workout steps against
  the planned time of the workout's timed steps. Not given when a step isn't timed (open, distance, press lap)
  or the workout repeats steps: Garmin's documentation doesn't settle whether a repeat count includes the first
  pass, so the planned time can't be known for sure.
"""

from dataclasses import dataclass

from cyclotron.science import _zones as zones

COUNTED_INTENSITY = {0, 5}  # active, interval (Garmin's intensity type)
POWER_TARGETS = {4, 7, 8, 9, 10}  # power, power_3s, power_10s, power_30s, power_lap (wkt_step_target)
HR_TARGETS = {1, 13}  # heart_rate, heart_rate_lap
TIMED = 0  # wkt_step_duration time
REPEAT_TYPES = set(range(6, 14)) | {17, 18, 27}  # every repeat_until_* duration type
POWER_SMOOTH_S = 3
POWER_OFFSET = 1000  # Garmin's workout_power: watts are stored plus 1000
HR_OFFSET = 100  # Garmin's workout_hr: bpm are stored plus 100


@dataclass
class Step:
    """One workout step from the FIT file."""

    index: int
    intensity: int | None
    duration_type: int | None
    duration_s: float | None
    target_type: int | None
    target_value: int | None
    custom_low: int | None
    custom_high: int | None


@dataclass
class Lap:
    """One lap from the FIT file, linked to its workout step."""

    lap_no: int
    step_index: int | None
    start_utc: int
    timer_s: float | None


# Garmin's execution score bands (ACT-RIDE-014, D0092): Good 67-100%, Average 34-66%, Low 0-33%.
SCORE_BANDS = ((67, "Good"), (34, "Average"), (0, "Low"))


def score_band(pct: float | None) -> str | None:
    """The band of a score, taken on the whole percentage it is shown as."""
    if pct is None:
        return None
    shown = round(pct)
    return next(name for floor, name in SCORE_BANDS if shown >= floor)


def power_range(step: Step, ftp: int | None) -> tuple[int, int] | None:
    """The target's whole-watt range, both ends included (a zone's top is the next zone's start minus 1)."""
    if step.target_value:  # a zone
        low, high = zones.power_range(step.target_value, ftp)
        return (low, high if high is not None else 10_000) if low is not None else None
    if step.custom_low is None or step.custom_high is None:
        return None
    out = []
    for value in (step.custom_low, step.custom_high):
        if value > POWER_OFFSET:
            out.append(value - POWER_OFFSET)
        elif ftp:
            out.append(zones.pct_of(ftp, value))
        else:
            return None
    return out[0], out[1]


def hr_range(step: Step, max_hr: int | None) -> tuple[int, int] | None:
    """A heart rate step's target range in bpm, or None without one."""
    if step.target_value:
        low, high = zones.hr_range(step.target_value, max_hr)
        return (low, high) if low is not None and high is not None else None
    if step.custom_low is None or step.custom_high is None:
        return None
    out = []
    for value in (step.custom_low, step.custom_high):
        if value > HR_OFFSET:
            out.append(value - HR_OFFSET)
        elif max_hr:
            out.append(zones.pct_of(max_hr, value))
        else:
            return None
    return out[0], out[1]


def _trailing(values: list, window: int) -> list[float | None]:
    """Trailing mean over the seconds with a value (Garmin's 3-second power is a trailing average)."""
    out: list[float | None] = []
    for i in range(len(values)):
        found = [v for v in values[max(0, i - window + 1) : i + 1] if v is not None]
        out.append(sum(found) / len(found) if found else None)
    return out


def _lap_indices(utc: list[int], laps: list[Lap], end_utc: int) -> dict[int, list[int]]:
    """Timeline indices of each lap: from the lap's start to the next lap's start (timer-on seconds only)."""
    ordered = sorted(laps, key=lambda lap: lap.start_utc)
    out: dict[int, list[int]] = {}
    for n, lap in enumerate(ordered):
        stop = ordered[n + 1].start_utc if n + 1 < len(ordered) else end_utc + 1
        out[lap.lap_no] = [i for i, t in enumerate(utc) if lap.start_utc <= t < stop]
    return out


def _inside(value: float, target: str, zone: int | None, low: int, high: int, ftp, max_hr) -> bool:
    """A zone target: the reading is in that zone. A custom range: between its ends, both included."""
    if zone:
        found = zones.power_zone(value, ftp) if target == "power" else zones.hr_zone(value, max_hr)
        return found == zone
    return low <= value <= high


def scored(
    steps: list[Step],
    laps: list[Lap],
    utc: list[int],
    power: list | None,
    hr: list | None,
    ftp: int | None,
    max_hr: int | None,
    spin_up_s: int,
) -> dict:
    """{'score_pct', 'steps': [...]} for a workout the athlete rode to targets themselves."""
    by_index = {s.index: s for s in steps}
    smooth = _trailing(power, POWER_SMOOTH_S) if power else None
    seconds = _lap_indices(utc, laps, utc[-1] if utc else 0)
    rows = []
    for lap in sorted(laps, key=lambda lap: lap.start_utc):
        step = by_index.get(lap.step_index) if lap.step_index is not None else None
        if step is None or step.intensity not in COUNTED_INTENSITY:
            continue
        if step.target_type in POWER_TARGETS and smooth is not None:
            target, values, found = "power", smooth, power_range(step, ftp)
        elif step.target_type in HR_TARGETS and hr is not None:
            target, values, found = "hr", hr, hr_range(step, max_hr)
        else:
            continue
        if found is None:
            continue
        low, high = found
        counted = seconds[lap.lap_no][spin_up_s:]
        inside = sum(
            1
            for i in counted
            if values[i] is not None and _inside(values[i], target, step.target_value, low, high, ftp, max_hr)
        )
        rows.append(
            {
                "lap_no": lap.lap_no,
                "step_index": step.index,
                "target": target,
                "target_low": low,
                "target_high": high,
                "counted_s": len(counted),
                "in_range_s": inside,
                "score_pct": round(inside / len(counted) * 100, 1) if counted else None,
            }
        )
    weighted = [r for r in rows if r["counted_s"]]
    total = sum(r["counted_s"] for r in weighted)
    score = round(sum(r["in_range_s"] for r in weighted) / total * 100, 1) if total else None
    return {"score_pct": score, "steps": rows}


def completed_pct(steps: list[Step], laps: list[Lap]) -> float | None:
    """ERG rides: timer time of the laps on workout steps against the planned time of the timed steps."""
    if not steps or any(s.duration_type in REPEAT_TYPES or s.duration_type != TIMED for s in steps):
        return None
    planned = sum(s.duration_s or 0 for s in steps)
    done = sum(lap.timer_s or 0 for lap in laps if lap.step_index is not None)
    return round(done / planned * 100, 1) if planned else None
