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


def switch(kind: str, weight: float | None, zones: bool) -> dict:
    """What a unit switch offers: W/kg only when there is a weight, Zones when the zone limits are known."""
    return {"kind": kind, "weight": bool(weight), "zones": zones, "no_weight": NO_WEIGHT}
