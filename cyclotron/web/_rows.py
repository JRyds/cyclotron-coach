"""Activity list rows as v1's final Activities list draws them (v1 activities.html, activity_page.list_figures and
sport_display headers, JP 11 Dec): the sport filter, and per sport the figures v1 showed in its columns. Used by
Activities and by Home's Latest activities, so both lists look the same."""

from decimal import ROUND_HALF_UP, Decimal

from cyclotron.web._common import duration as clock

# v1 views.LIST_SPORTS: filter key -> (name, FIT sports). Anything else is Other.
LIST_SPORTS = {"cycling": ("Cycling", ("cycling",)), "running": ("Running", ("running",)),
               "walking": ("Walking", ("walking",)), "hiking": ("Hiking", ("hiking",)),
               "strength": ("Strength", ("training",))}  # fmt: skip
FILTERS = (
    [("", "All", None)]
    + [(k, name, k) for k, (name, _) in LIST_SPORTS.items()]
    + [("other", "Other sports and multisport", "other")]
)
NAMED = {s for _, sports in LIST_SPORTS.values() for s in sports}
FOOT = ("Distance", "Time", "Avg Pace", "Total Ascent")  # v1 walking, running and hiking headers (Calories not kept)
HEADERS = {"cycling": ("Distance", "Time", "Avg Speed", "Total Ascent", "Normalized Power"),
           "walking": FOOT, "running": FOOT, "hiking": FOOT,
           "training": ("Time", "Work Time", "Avg HR")}  # fmt: skip
OTHER = ("Time", "Distance", "Avg HR")


def dec(value: float, places: int) -> str:
    """Half up, as v1 and Connect round."""
    return str(Decimal(str(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def in_filter(sport: str | None, key: str) -> bool:
    if not key:
        return True
    if key == "other":
        return sport not in NAMED
    return sport in LIST_SPORTS[key][1]


def _value(label: str, a: dict) -> str | None:
    dist, time = a.get("distance_m"), a.get("timer_s")
    match label:
        case "Distance":
            return f"{dec(dist / 1000, 2)} km" if dist else None
        case "Time":
            return clock(time) if time else None
        case "Work Time":
            return clock(a["work_s"]) if a.get("work_s") else None
        case "Avg Speed":
            return f"{dec(dist / time * 3.6, 1)} kph" if dist and time else None
        case "Avg Pace":
            return f"{clock(time / (dist / 1000))} /km" if dist and time else None
        case "Total Ascent":
            return f"{dec(a['ascent_m'], 0)} m" if a.get("ascent_m") is not None and not a.get("indoor") else None
        case "Normalized Power":
            return f"{dec(a['np'], 0)} W" if a.get("np") else None
        case "Avg HR":
            return f"{dec(a['avg_hr'], 0)} bpm" if a.get("avg_hr") else None
    return None


def row(a: dict) -> dict:
    """One list row: title, the line under it (coaching state), date, figures in fixed columns, phone time."""
    figures = []
    for label in HEADERS.get(a.get("sport"), OTHER):
        text = _value(label, a)
        figures.append({"label": label, "text": text} if text else None)
    return {"id": a["id"], "sport": a.get("sport"), "title": a.get("name") or (a.get("sport") or "Activity").capitalize(),
            "sub": " · ".join(x for x in (a.get("status"), "Hidden" if a.get("hidden") else "") if x),
            "day": a.get("local_date"), "figures": figures, "time": clock(a["timer_s"]) if a.get("timer_s") else ""}  # fmt: skip
