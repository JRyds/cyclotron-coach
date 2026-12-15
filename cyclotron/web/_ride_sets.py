"""The Activity page's Sets tab for strength activities: each active set and the same added up per exercise, from the
stored FIT `set` messages (the part's sets_json). Ported from v1's strength_sets (app/activity_data.py) without its
Rest and Volume columns, which JP kept out (12 Dec). Display only: nothing is worked out beyond adding up."""

from cyclotron.fit import api as fit
from cyclotron.science import api as science

NOT_IDENTIFIED = "Not identified"  # Connect's "Choose an Exercise": the watch couldn't tell which exercise it was
EXERCISE_WORDS = {
    "sit_up": "Sit-up",
    "push_up": "Push-up",
    "pull_up": "Pull-up",
    "warm_up": "Warm-up",
}  # v1, from Connect
ACTIVE = 1  # FIT set_type: 1 active, 0 rest


def _first(value):
    """Garmin lists the watch's guesses best first (category, category_subtype); the first is its pick."""
    return value[0] if isinstance(value, list) and value else None if isinstance(value, list) else value


def name(category_code, subtype_code) -> str:
    """The exercise as Connect names it: Garmin's exercise where the file has one, else its category."""
    category = fit.type_name("exercise_category", _first(category_code))
    if not category or category == "unknown":
        return NOT_IDENTIFIED
    exercise = fit.type_name(f"{category}_exercise_name", _first(subtype_code))
    key = exercise or category
    return EXERCISE_WORDS.get(key) or " ".join(word.capitalize() for word in key.split("_"))


def _kg(kilos: float | None) -> str:
    return f"{kilos:g} kg" if kilos else "–"  # no load recorded: a dash (v1 read Bodyweight for catalogue exercises)


def build(part: dict | None) -> dict | None:
    """{"sets": rows, "exercises": rows} for a session with active sets, else None."""
    sets, totals = [], {}
    for s in (part or {}).get("sets_json") or []:
        if s.get("set_type") != ACTIVE:
            continue
        label, secs, reps, kilos = (
            name(s.get("category"), s.get("category_subtype")),
            s.get("duration_s") or 0,
            s.get("repetitions"),
            s.get("weight_kg"),
        )
        sets.append(
            {
                "exercise": label,
                "time": science.clock(secs),
                "reps": reps if reps is not None else "–",
                "weight": _kg(kilos),
            }
        )
        t = totals.setdefault(label, {"seconds": 0, "reps": 0, "kg": 0.0})
        t["seconds"] += secs
        t["reps"] += reps or 0
        t["kg"] = max(t["kg"], kilos or 0)
    if not sets:
        return None
    return {"sets": sets, "exercises": [{"exercise": k, "time": science.clock(t["seconds"]), "reps": t["reps"], "weight": _kg(t["kg"])}
                                        for k, t in totals.items()]}  # fmt: skip
