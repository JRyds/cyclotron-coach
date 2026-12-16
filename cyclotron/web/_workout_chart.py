"""Workout display helpers: athlete figures, folded step summaries, live watts/bpm beside %, and zone options."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.science import api as science
from cyclotron.web._workout_form import SLOTS, step_data, whole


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
            targets.append(calendar.target_text(t, figures["ftp"], figures["max_hr"]))
    return {"type": calendar.STEP_TYPES.get(d["type"], "Step"), "line": line, "targets": " · ".join(targets)}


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
