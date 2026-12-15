"""W/kg on the Activity page: a power figure carries its W/kg value in data-alt, and the page's Power unit switch
(static/ride.js) swaps the two (v1's `.sw` pattern, activity.js applySwitches). The weight is the dated weight in
force on the ride day (the bundle's weight_used_kg). Without a weigh-in a figure stays plain watts: no weight is
ever guessed."""

from markupsafe import Markup

from cyclotron.science import api as science

NO_WEIGHT = "No weight from Garmin"  # Home's words for a missing weight (home.html)


def swap(text, alt: str | None, kind: str = "power"):
    """`text`, switchable to `alt` (plain text when there is no alt)."""
    if not alt:
        return text
    return Markup('<span class="sw" data-switch="{}" data-alt="{}">{}</span>').format(kind, alt, text)


def per_kg(watts, weight: float | None) -> str | None:
    return science.dec(watts / weight, 2) if watts is not None and weight else None


def watts_text(watts, weight: float | None):
    """ "172 W", switchable to "2.31 W/kg"."""
    if watts is None:
        return None
    return swap(f"{science.dec(watts, 0)} W", f"{per_kg(watts, weight)} W/kg" if weight else None)


def number(watts, weight: float | None, text: str | None = None):
    """The number alone (headline figures, table cells), switchable to W/kg's number."""
    return swap(text if text is not None else science.dec(watts, 0), per_kg(watts, weight))


def unit(weight: float | None):
    """The unit "W" next to a number or under a column heading, switchable to "W/kg"."""
    return swap("W", "W/kg" if weight else None)


def pct_max(bpm, max_hr: int | None) -> str | None:
    return science.dec(bpm / max_hr * 100, 0) if bpm is not None and max_hr else None


def hr_text(bpm, max_hr: int | None):
    """ "140 bpm", switchable to "76% of max" (the max HR in force on the ride day)."""
    if bpm is None:
        return None
    return swap(f"{science.dec(bpm, 0)} bpm", f"{pct_max(bpm, max_hr)}% of max" if max_hr else None, "hr")


def hr_number(bpm, max_hr: int | None, text: str):
    return swap(text, pct_max(bpm, max_hr), "hr")


def hr_unit(max_hr: int | None):
    return swap("bpm", "% of max" if max_hr else None, "hr")


def switch(kind: str, weight: float | None, zones: bool, pct: bool = False) -> dict:
    """What a unit switch offers: W/kg only when there is a weight, % max when there is a max HR, Zones when the
    zone limits are known."""
    return {"kind": kind, "weight": bool(weight), "zones": zones, "pct": pct, "no_weight": NO_WEIGHT}
