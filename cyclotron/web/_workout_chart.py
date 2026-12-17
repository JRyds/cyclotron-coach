"""Workout display helpers: athlete figures, folded step summaries, live watts/bpm beside %, and zone options."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.science import api as science
from cyclotron.web._workout_form import SLOTS, step_data, whole

# Plain display names for CycloTron pages only (stored values and Garmin export keep calendar._limits names).
PLAIN_STEP_TYPES = {
    "warmup": "Warm-up",
    "active": "Work",
    "recover": "Recovery",
    "rest": "Rest",
    "cooldown": "Cool-down",
    "other": "Other",
}
PLAIN_TARGET_KINDS = {
    **calendar.TARGET_KINDS,
    "open": "No target",
    "power_pct_ftp": "Power",
}


def plain_target(text: str) -> str:
    """Plain target wording for CycloTron pages: 'Power ...' for 'Custom Power ...', 'No target' for 'No Target'."""
    if text == "No Target":
        return "No target"
    if text.startswith("Custom Power "):
        return "Power " + text.removeprefix("Custom Power ")
    return text


def plain_steps(items: list[dict]) -> list[dict]:
    """Convert workout_figures()['steps'] to plain CycloTron step and target names."""

    def one(step: dict) -> dict:
        return {
            **step,
            "type": PLAIN_STEP_TYPES.get(step.get("step_type"), step.get("type", "")),
            "target": plain_target(step["target"]),
            "secondary": plain_target(step["secondary"]) if step.get("secondary") else None,
        }

    out = []
    for item in items:
        if item.get("item") == "repeat":
            out.append({**item, "steps": [one(s) for s in item["steps"]]})
        else:
            out.append(one(item))
    return out


def plan_steps(workout: calendar.Workout | None, figures: dict) -> list[dict]:
    """Plain step lines for under a plan card's step chart (repeats shown once as '4 x')."""
    if workout is None:
        return []
    ftp, max_hr = figures.get("ftp"), figures.get("max_hr")

    def line(step: calendar.Step) -> str:
        name = PLAIN_STEP_TYPES.get(step.type, step.type)
        dur = calendar.step_duration_text(step, ftp, max_hr)
        tgt = plain_target(calendar.target_text(step.target, ftp, max_hr))
        parts = [name, dur, tgt]
        if step.secondary.is_range:
            parts.append(plain_target(calendar.target_text(step.secondary, ftp, max_hr)))
        return " · ".join(parts)

    out = []
    for item in workout.items:
        if isinstance(item, calendar.Step):
            out.append({"item": "step", "line": line(item)})
        else:
            out.append({"item": "repeat", "label": f"{item.count} x", "steps": [line(s) for s in item.steps]})
    return out


def figures_for(athlete_id: int, today: date) -> dict:
    """Today's FTP, max HR, and ERG flag for the builder and workout page."""
    vals = athletes.values_on(athlete_id, today)
    settings = athletes.settings_on(athlete_id, today)
    return {
        "ftp": round(vals["ftp"]["value"]) if vals.get("ftp") else None,
        "max_hr": round(vals["max_hr"]["value"]) if vals.get("max_hr") else None,
        "erg": bool(settings.get("erg")),
    }


def summary(d: dict, figures: dict) -> dict:
    """A step's folded line: its duration and targets in Connect's words, from the draft as typed."""
    data = step_data(d, "x", {})
    line = calendar.DURATION_KINDS.get(data["duration_kind"], "")
    try:
        step = calendar.Step.model_validate({**data, "target": {"kind": "open"}, "secondary": {"kind": "open"}})
        line = calendar.step_duration_text(step, figures["ftp"], figures["max_hr"])
    except ValueError:
        pass
    targets = []
    for slot in ("target", "secondary"):
        try:
            t = calendar.Target.model_validate(data[slot])
        except ValueError:
            continue
        if t.is_range:
            targets.append(plain_target(calendar.target_text(t, figures["ftp"], figures["max_hr"])))
    return {"type": PLAIN_STEP_TYPES.get(d["type"], "Step"), "line": line, "targets": " · ".join(targets)}


def beside(d: dict, figures: dict) -> dict:
    """Today's watts or bpm beside each % field that holds a number."""
    out = {}

    def put(key: str, of: int | None, unit: str) -> None:
        value = whole(d[key])
        if of and value:
            out[key] = f"{science.pct_of(of, value)} {unit}"

    put("hr_pct", figures["max_hr"], "bpm")
    put("pw_pct", figures["ftp"], "W")
    for slot in SLOTS:
        for f in ("plow", "phigh"):
            put(f"{slot}-{f}", figures["ftp"], "W")
        for f in ("hlow", "hhigh"):
            put(f"{slot}-{f}", figures["max_hr"], "bpm")
    return out


def zone_options(figures: dict) -> dict:
    """The zone choices with their names and today's ranges: 'Zone 3 Tempo (84-100 W)'."""
    power, hr = [], []
    for z in range(1, calendar.POWER_ZONES + 1):
        if figures["ftp"]:
            text = calendar.target_text(calendar.Target(kind="power_zone", zone=z), figures["ftp"], None)
            power.append((z, text.removeprefix("Power ")))
        else:
            power.append((z, f"Zone {z} {science.POWER_NAMES[z - 1]}"))
    for z in range(1, calendar.HR_ZONES + 1):
        if figures["max_hr"]:
            text = calendar.target_text(calendar.Target(kind="hr_zone", zone=z), None, figures["max_hr"])
            hr.append((z, text.removeprefix("Heart Rate ")))
        else:
            hr.append((z, f"Zone {z} {science.HR_NAMES[z - 1]}"))
    return {"power": power, "hr": hr}


def _axis_ticks(total_s: int) -> list[dict]:
    """4-6 readable clock ticks along [0, total_s] for the step chart x-axis."""
    if total_s <= 0:
        return []
    step_choices = (60, 120, 300, 600, 900, 1200, 1800, 3600)
    step_s = next((s for s in step_choices if total_s / s <= 6), 3600)
    marks = list(range(0, total_s, step_s))
    if not marks or total_s - marks[-1] >= step_s * 0.45:
        marks.append(total_s)
    else:
        marks[-1] = total_s
    return [
        {
            "pct": round(t / total_s * 100, 2),
            "text": science.clock(t),
            "edge": "start" if i == 0 else ("end" if i == len(marks) - 1 else "mid"),
        }
        for i, t in enumerate(marks)
    ]


def chart_view(workout: calendar.Workout | None, figures: dict) -> dict:
    """Enriched bars (with hover/tap tooltip details) and time x-axis ticks for _step_chart.html."""
    if workout is None:
        return {"bars": [], "ticks": [], "has_open": False}
    raw_bars = calendar.chart(workout)
    flat = calendar.flat_steps(workout)
    ftp, max_hr = figures.get("ftp"), figures.get("max_hr")
    total_s, open_steps = calendar.total_time(workout)
    elapsed_s, seen_open = 0, False
    bars = []
    for bar, (step, _, _) in zip(raw_bars, flat, strict=True):
        if step.duration_kind == "time" and not seen_open:
            end_s = elapsed_s + step.duration_s
            span = f"{science.clock(elapsed_s)}–{science.clock(end_s)}"
            elapsed_s = end_s
        else:
            seen_open = True
            span = ""
        align = "left" if bar.x_pct < 18 else ("right" if bar.x_pct + bar.width_pct > 82 else "center")
        title = PLAIN_STEP_TYPES.get(step.type, calendar.STEP_TYPES[step.type])
        dur = calendar.step_duration_text(step, ftp, max_hr)
        bars.append(
            {
                "width_pct": bar.width_pct,
                "height_pct": bar.height_pct,
                "step_type": bar.step_type,
                "no_target": bar.no_target,
                "label": f"{title}, {dur}",
                "title": title,
                "duration": dur,
                "target": plain_target(calendar.target_text(step.target, ftp, max_hr)),
                "secondary": plain_target(calendar.target_text(step.secondary, ftp, max_hr))
                if step.secondary.is_range
                else "",
                "note": step.note,
                "span": span,
                "align": align,
            }
        )
    return {"bars": bars, "ticks": [] if open_steps else _axis_ticks(total_s), "has_open": bool(open_steps)}
