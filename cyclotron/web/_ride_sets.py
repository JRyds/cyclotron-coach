"""The Activity page's Sets tab for strength activities: each active set and the same added up per exercise, from the
stored FIT `set` messages (the part's sets_json). Ported from v1's strength_sets (app/activity_data.py) without its
Rest and Volume columns, which JP kept out (12 Dec). Display only: nothing is worked out beyond adding up."""

import json
from pathlib import Path

from cyclotron.fit import api as fit
from cyclotron.science import api as science

NOT_IDENTIFIED = "Not identified"  # Connect's "Choose an Exercise": the watch couldn't tell which exercise it was
EXERCISE_WORDS = {
    "sit_up": "Sit-up",
    "push_up": "Push-up",
    "pull_up": "Pull-up",
    "warm_up": "Warm-up",
}  # v1, from Connect
# Connect's exercise catalogue, entries it marks isBodyWeight (v1's app/reference file, read from Connect by v1 on 2 Dec
# 2026): a set at 0 kg on one of these reads "Bodyweight". Copied unchanged; not read from Connect again for v2.
BODYWEIGHT = frozenset(
    (c, e)
    for c, e in json.loads((Path(__file__).parent / "connect_bodyweight_exercises.json").read_text())["bodyweight"]
)
ACTIVE = 1  # FIT set_type: 1 active, 0 rest


def _first(value):
    """Garmin lists the watch's guesses best first (category, category_subtype); the first is its pick."""
    return value[0] if isinstance(value, list) and value else None if isinstance(value, list) else value


def names(category_code, subtype_code) -> tuple[str | None, str | None]:
    """Garmin's category and exercise (lowercase profile names) of a set; None where the file has none."""
    category = fit.type_name("exercise_category", _first(category_code))
    if not category or category == "unknown":
        return None, None
    return category, fit.type_name(f"{category}_exercise_name", _first(subtype_code))


def name(category: str | None, exercise: str | None) -> str:
    """The exercise as Connect names it: Garmin's exercise where the file has one, else its category."""
    if not category:
        return NOT_IDENTIFIED
    key = exercise or category
    return EXERCISE_WORDS.get(key) or " ".join(word.capitalize() for word in key.split("_"))


def _connect_key(word: str) -> str:
    key = word.upper()  # Connect writes the profile's names in capitals, with an underscore first before a digit
    return "_" + key if key[0].isdigit() else key


def is_bodyweight(category: str | None, exercise: str | None) -> bool:
    """A set with no exercise is looked up as its category's own entry, as Connect does."""
    return bool(category) and (_connect_key(category), _connect_key(exercise or category)) in BODYWEIGHT


def _kg(kilos: float | None, bodyweight: bool = False) -> str:
    """kg when there is a load, "Bodyweight" for no load on a catalogue bodyweight exercise, else a dash."""
    return f"{kilos:g} kg" if kilos else "Bodyweight" if bodyweight else "–"


def build(part: dict | None) -> dict | None:
    """{"sets": rows, "exercises": rows} for a session with active sets, else None. The Exercises table reads
    Bodyweight only when every set of that exercise is a bodyweight set with no load (as v1 and Connect)."""
    sets, totals = [], {}
    for s in (part or {}).get("sets_json") or []:
        if s.get("set_type") != ACTIVE:
            continue
        category, exercise = names(s.get("category"), s.get("category_subtype"))
        label, secs, reps, kilos = (
            name(category, exercise),
            s.get("duration_s") or 0,
            s.get("repetitions"),
            s.get("weight_kg"),
        )
        bodyweight = not kilos and is_bodyweight(category, exercise)
        sets.append({"exercise": label, "time": science.clock(secs), "reps": reps if reps is not None else "–",
                     "weight": _kg(kilos, bodyweight)})  # fmt: skip
        t = totals.setdefault(label, {"seconds": 0, "reps": 0, "kg": 0.0, "bodyweight": True})
        t["seconds"] += secs
        t["reps"] += reps or 0
        t["kg"] = max(t["kg"], kilos or 0)
        t["bodyweight"] = t["bodyweight"] and bodyweight
    if not sets:
        return None
    return {"sets": sets, "exercises": [{"exercise": k, "time": science.clock(t["seconds"]), "reps": t["reps"],
                                         "weight": _kg(t["kg"], t["bodyweight"])} for k, t in totals.items()]}  # fmt: skip
