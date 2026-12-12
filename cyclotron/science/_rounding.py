"""How figures are shown on every page (ACT-026, G47): rounded half up at the precision shown, as Garmin Connect
shows them. Python's round(), f-string formats and JavaScript's toFixed round the float's binary value, and banker's
rounding sends a half to the even number, so 59.65 kg would show as 59.6 and 2.5 as 2; Connect shows 59.7 and 3.

Only what is shown is rounded here. Stored figures keep their precision. No web code (CLAUDE.md, module roles).
"""

from decimal import ROUND_HALF_UP, Decimal


def _half_up(v: float, digits: int) -> Decimal:
    # repr gives the shortest decimal that reads back as the same float, which is the figure as recorded (59.65).
    return Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)


def whole(v: float) -> int:
    """A figure rounded half up to a whole number (2.5 is 3, -2.5 is -3), as a number."""
    return int(_half_up(v, 0))


def rounded(v: float, digits: int = 0) -> float | int:
    """A figure rounded half up, as a number for a page or a chart (a whole number when digits is 0)."""
    return whole(v) if digits == 0 else float(_half_up(v, digits))


def dec(v: float, digits: int = 1, sign: bool = False, commas: bool = True) -> str:
    """A figure rounded half up to the digits shown, with thousands separators as Connect shows them."""
    d = _half_up(v, digits)
    if d == 0:
        d = abs(d)  # never "-0.0"
    spec = ("+" if sign else "") + ("," if commas else "") + "f"
    return format(d, spec)


def num(v, unit: str = "", digits: int = 0) -> str:
    """A figure with its unit, or a dash when there is none."""
    if v is None:
        return "–"
    text = dec(v, digits)
    return f"{text} {unit}".strip() if unit else text


def clock(seconds: float) -> str:
    """Connect's duration style: h:mm:ss, or m:ss under an hour."""
    total = whole(seconds)
    h, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def hm(seconds: float | None) -> str:
    """A duration in hours and minutes (7h 05m)."""
    if seconds is None:
        return "–"
    s = whole(seconds)
    return f"{s // 3600}h {s % 3600 // 60:02d}m"


def time_of_day(seconds: float | None) -> str:
    """Seconds after midnight as a 24-hour time (23:40)."""
    if seconds is None:
        return "–"
    s = whole(seconds) % 86400
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}"


def short_duration(seconds) -> str:
    """A duration for lists (1h 05m, or 45m under an hour); blank when there is none."""
    if not seconds:
        return ""
    minutes = int(seconds) // 60
    return f"{minutes // 60}h {minutes % 60:02d}m" if minutes >= 60 else f"{minutes}m"


def speed(metres, seconds) -> str:
    """Average speed as Connect lists it (25.2 kph); blank when there is none."""
    return f"{dec(metres / seconds * 3.6, 1)} kph" if metres and seconds else ""


def pace(metres, seconds) -> str:
    """Average pace per kilometre as Connect lists it (5:42 /km); blank when there is none."""
    return f"{clock(seconds / (metres / 1000))} /km" if metres and seconds else ""


def km(metres) -> str:
    """A distance in kilometres to one decimal (42.2 km); blank when there is none."""
    return f"{dec(metres / 1000, 1)} km" if metres else ""


STEP_TYPES = {
    "warmup": "Warm-up",
    "cooldown": "Cool-down",
    "active": "Active",
    "rest": "Rest",
    "recovery": "Recovery",
    "interval": "Interval",
    "other": "Other",
}


def step_type_name(intensity: str | None) -> str | None:
    """Format a FIT lap or workout step intensity name as Connect displays it."""
    if not intensity:
        return None
    return STEP_TYPES.get(intensity, intensity.replace("_", " ").capitalize())
