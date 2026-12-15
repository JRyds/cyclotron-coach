"""The Activity page's ride chart and route map data, from the stored 1-second streams (display only).

The streams are cut down to at most MAX_POINTS points by averaging, so a six hour ride is as light as a short one.
The browser (static/ride.js) draws the chart and map from this; Chart figures, the text version, is worked out here
from every second.
"""

import math

from cyclotron.science import api as science
from cyclotron.web import _ride_units as ride_units

MAX_POINTS = 1500
STOP_S = (
    180  # a stop: standing still 3 minutes or more, as the coach and Home count it (science STOP_MIN_S, not exported)
)
SEMI = 180 / 2**31  # FIT semicircles to degrees
# key -> (stream column, label, chip class, drawn as a line)
LINES = {"elevation": ("altitude_m", "Elevation", "no-dot"), "power": ("power_w", "Power", "power"),
         "hr": ("heart_rate_bpm", "Heart Rate", "hr"), "cadence": ("cadence_rpm", "Cadence", "cadence"),
         "speed": ("speed_mps", "Speed", "speed")}  # fmt: skip
ON = {"elevation", "power", "hr"}  # shown at first (the draft); cadence and speed start off


def _col(streams: dict, name: str) -> list | None:
    values = streams.get(name) or (streams.get("enhanced_" + name) if name == "speed_mps" else None)
    return values if values and any(v is not None for v in values) else None


def _mean(values: list) -> float | None:
    got = [v for v in values if v is not None]
    return sum(got) / len(got) if got else None


def _cut(values: list, step: int) -> list:
    out = []
    for i in range(0, len(values), step):
        m = _mean(values[i : i + step])
        out.append(None if m is None else round(m, 1))
    return out


def _stops(speed: list | None, power: list | None, step: int) -> list[dict]:
    """Standing still (under STILL_KPH) and not pedalling, the same still seconds NP uses."""
    if not speed:
        return []
    power = power or [None] * len(speed)
    out, run = [], None
    for i, v in enumerate([*speed, 99]):
        still = v is not None and v * 3.6 < science.STILL_KPH and not (power[i] if i < len(power) else 0)
        if still and run is None:
            run = i
        elif not still and run is not None:
            if i - run >= STOP_S:
                out.append({"at": run // step, "seconds": i - run})
            run = None
    return out


def _figures(
    label: str, values: list, unit: str, places: int = 0, low: bool = True, skip_zero: bool = False
) -> dict | None:
    got = [(i, v) for i, v in enumerate(values) if v is not None and not (skip_zero and v == 0)]
    if not got:
        return None
    at, top = max(got, key=lambda p: p[1])
    shown = lambda v: f"{science.dec(v, places)} {unit}"  # noqa: E731
    return {"label": label, "average": shown(sum(v for _, v in got) / len(got)), "highest": shown(top),
            "lowest": shown(min(v for _, v in got)) if low else None, "at": science.clock(at)}  # fmt: skip


def build(
    streams: dict, weight_kg: float | None, indoor: bool, ftp: int | None = None, max_hr: int | None = None
) -> dict | None:
    """The chart's data and chips, the route and Chart figures; None when the ride has no streams to draw. `ftp` and
    `max_hr` are the values in force on the ride day: they give the zone limits for the Zones option."""
    raw = {key: _col(streams, col) for key, (col, _, _) in LINES.items()}
    raw = {k: v for k, v in raw.items() if v is not None}
    if indoor:
        raw.pop("elevation", None)
    if not (raw.keys() & {"power", "hr", "speed", "cadence"}):
        return None
    n = len(next(iter(raw.values())))
    step = max(1, math.ceil(n / MAX_POINTS))
    dist = _col(streams, "distance_m")
    data = {"step": step, "series": {k: _cut(v, step) for k, v in raw.items()}, "weight": weight_kg,
            "km": [round(dist[min(i + step - 1, n - 1)] / 1000, 3) if dist and dist[min(i + step - 1, n - 1)] is not None else None
                   for i in range(0, n, step)] if dist else None,
            "stops": _stops(raw.get("speed"), raw.get("power"), step), "route": None,
            "power_starts": science.power_starts(ftp) if ftp and "power" in raw else None,
            "hr_floors": science.hr_floors(max_hr) if max_hr and "hr" in raw else None, "max_hr": max_hr}  # fmt: skip
    lat, lon = _col(streams, "position_lat_semicircles"), _col(streams, "position_long_semicircles")
    if lat and lon and not indoor:
        route = [[round(a * SEMI, 5), round(b * SEMI, 5)] if a is not None and b is not None else None
                 for a, b in zip(lat[::step], lon[::step], strict=False)]  # fmt: skip
        if sum(p is not None for p in route) >= 10:
            data["route"] = route
    chips = [{"key": k, "label": LINES[k][1], "css": LINES[k][2], "on": k in ON} for k in LINES if k in raw]
    units = {"elevation": ("m", 0), "power": ("W", 0), "hr": ("bpm", 0), "cadence": ("rpm", 0), "speed": ("kph", 1)}
    table = []
    for k, v in raw.items():
        series = [x * 3.6 if x is not None and k == "speed" else x for x in v]
        fig = _figures(
            LINES[k][1], series, units[k][0], units[k][1], low=k in ("elevation", "hr"), skip_zero=k == "cadence"
        )
        if fig:
            table.append(fig)
    switches = {
        "power": ride_units.switch("power", weight_kg, bool(data["power_starts"])) if "power" in raw else None,
        "hr": ride_units.switch("hr", None, True, True) if data["hr_floors"] else None,
    }
    return {"data": data, "chips": chips, "figures": table, "switches": switches, "has_distance": bool(dist), "has_map": data["route"] is not None,
            "stops": data["stops"], "stop_minutes": STOP_S // 60}  # fmt: skip
