"""An activity as sections, for the coach (D0136, design note docs/archive/design/p8-coach-reads-the-ride.md).

Pure maths on timer-time series (app/timeline.py): no database or web code. Outdoors the sections follow the
terrain: Garmin's ClimbPro climbs from the file first, then every other climb, rise and descent CycloTron finds from
elevation over distance, flat stretches between them, and stops. Indoors they follow the laps (workout steps when the
ride followed a workout), otherwise the steady blocks. Each section carries its own figures; the activity's efforts
and stops are placed in their sections, and power and heart rate are given by third (or by hour from 3 hours).

Terrain rules (sources in docs/ref/coaching-methods.md section 11):
- Elevation is read every 10 metres of distance, from moving seconds only (speed at or above the activity page's
  standing-still line, STILL_KPH), so a stop's barometric drift isn't read as a rise.
- Turning points: a rise or fall counts once elevation has moved 3 metres from the last high or low point
  (GoldenCheetah's default elevation hysteresis).
- In each rise or fall between turning points, the section is the stretch with the most elevation change whose
  average gradient is at least 3% (the floor of Garmin's ClimbPro and Hammerhead's Climber), with its flat ends
  trimmed: it starts where the next 3 metres come at 3% or steeper (within 100 metres) and ends where the last 3
  metres did, the same two figures. It must change at least 3 metres, and a gradient steeper than the steepest road on record (37.45%, Ffordd Pen Llech, Guinness World
  Records 2019) is elevation noise and isn't kept.
- A climb is a rise of at least 20 metres of elevation gain at 3% or steeper (no minimum horizontal length, so
  steep punchy climbs count too); a smaller rise of at least 10 metres gain at 3% or steeper is a short rise.
  Descents and short drops use the same rule downhill. Smaller bumps (< 10 m) stay part of flat/rolling stretches so
  long endurance rides aren't flooded with tiny sections.
- ClimbPro climbs (start to complete) come first: a climb or rise CycloTron finds inside one is part of it.
"""

from dataclasses import dataclass, field

from cyclotron.science import _steady_blocks as steady_blocks
from cyclotron.science._section_figures import figures

STEP_M = 10
HYSTERESIS_M = 3.0
MIN_GRADE_PCT = 3.0
MAX_GRADE_PCT = 37.45
CLIMB_MIN_GAIN_M = 20.0
RISE_MIN_GAIN_M = 10.0
STILL_KPH = 1.0  # as activity_page.STILL_KPH
HOURS_FROM_S = 3 * 3600  # power and heart rate by hour from 3 hours, by third below
UPHILL = ("climb", "rise")


@dataclass
class Inputs:
    """What the sections are worked out from. Series are per timer second, None where there is no data; speed in
    m/s, distance and altitude in metres."""

    sport: str
    indoor: bool
    series: dict[str, list]
    ftp: int | None = None
    max_hr: int | None = None
    weight_kg: float | None = None
    climbpro: list[tuple[int, int]] = field(default_factory=list)  # (start_s, end_s) on timer time
    laps: list[int] = field(default_factory=list)  # lap start offsets, the first at 0
    lap_noun: str = "lap"  # "step" when the laps are a workout's steps
    efforts: list[dict] = field(default_factory=list)  # {start_s, duration_s}, as the activity page lists them
    stops: list[dict] = field(default_factory=list)  # {at_s, seconds, width_s, kind}, as the activity page
    pauses: list[int] = field(default_factory=list)  # timer offsets where Garmin's timer stopped


# ---------- terrain ----------


def _points(distance: list, altitude: list, speed: list | None) -> list[tuple[float, float, int]]:
    """(distance, altitude, timer second) every STEP_M of distance, moving seconds only."""
    out: list[tuple[float, float, int]] = []
    next_m = None
    for i, (d, a) in enumerate(zip(distance, altitude, strict=False)):
        if d is None or a is None:
            continue
        if speed is not None and (speed[i] is None or speed[i] * 3.6 < STILL_KPH):
            continue
        if next_m is None or d >= next_m:
            out.append((d, a, i))
            next_m = (d // STEP_M + 1) * STEP_M
    return out


def turning_points(pts: list[tuple[float, float, int]]) -> list[int]:
    """Indexes into pts of each high and low point, the first and last point included (hysteresis HYSTERESIS_M)."""
    if len(pts) < 2:
        return []
    turns = [0]
    lo = hi = 0
    direction = 0  # 1 rising, -1 falling, 0 not yet known
    for k in range(1, len(pts)):
        y = pts[k][1]
        if y >= pts[hi][1]:
            hi = k
        if y <= pts[lo][1]:
            lo = k
        if direction >= 0 and pts[hi][1] - y >= HYSTERESIS_M and hi > turns[-1]:
            if direction == 0 and lo < hi:
                turns[-1] = lo
            turns.append(hi)
            direction, lo = -1, k
        elif direction <= 0 and y - pts[lo][1] >= HYSTERESIS_M and lo > turns[-1]:
            if direction == 0 and hi < lo:
                turns[-1] = hi
            turns.append(lo)
            direction, hi = 1, k
    if turns[-1] != len(pts) - 1:
        turns.append(len(pts) - 1)
    return turns


def steepest(pts: list[tuple[float, float, int]], a: int, b: int, sign: int) -> tuple[int, int] | None:
    """Within pts[a..b], the stretch with the most change in the direction `sign` at MIN_GRADE_PCT or more, its flat
    ends trimmed. None when there is none of at least HYSTERESIS_M."""
    best = None
    for i in range(a, b):
        for j in range(i + 1, b + 1):
            length = pts[j][0] - pts[i][0]
            change = (pts[j][1] - pts[i][1]) * sign
            if length <= 0 or change * 100 / length < MIN_GRADE_PCT:
                continue
            if best is None or change > best[0] or (change == best[0] and length < best[1]):
                best = (change, length, i, j)
    if best is None:
        return None
    _, _, i, j = best
    reach = HYSTERESIS_M * 100 / MIN_GRADE_PCT  # 3 metres at 3% takes 100 metres

    def steep_after(k: int) -> bool:  # the next 3 metres come within `reach`
        m = next((m for m in range(k + 1, j + 1) if (pts[m][1] - pts[k][1]) * sign >= HYSTERESIS_M), None)
        return m is not None and pts[m][0] - pts[k][0] <= reach

    def steep_before(k: int) -> bool:  # the last 3 metres came within `reach`
        m = next((m for m in range(k - 1, i - 1, -1) if (pts[k][1] - pts[m][1]) * sign >= HYSTERESIS_M), None)
        return m is not None and pts[k][0] - pts[m][0] <= reach

    while i < j and not steep_after(i):
        i += 1
    while j > i and not steep_before(j):
        j -= 1
    length, change = pts[j][0] - pts[i][0], (pts[j][1] - pts[i][1]) * sign
    if change < HYSTERESIS_M or length <= 0 or change * 100 / length > MAX_GRADE_PCT:
        return None
    return i, j


def terrain(series: dict[str, list]) -> list[dict]:
    """Climbs, rises and descents found from elevation over distance: {kind, start_s, end_s}, in time order."""
    distance, altitude = series.get("distance"), series.get("altitude")
    if not distance or not altitude:
        return []
    pts = _points(distance, altitude, series.get("speed"))
    turns = turning_points(pts)
    found = []
    todo = [(a, b, 1 if pts[b][1] > pts[a][1] else -1) for a, b in zip(turns, turns[1:], strict=False)]
    while todo:  # a leg can hold more than one: a bridge, a flat, then a climb, with no 3-metre fall between
        a, b, sign = todo.pop()
        span = steepest(pts, a, b, sign)
        if span is None:
            continue
        i, j = span
        todo += [(a, i, sign), (j, b, sign)]
        gain = abs(pts[j][1] - pts[i][1])
        if gain < RISE_MIN_GAIN_M:
            continue
        big = gain >= CLIMB_MIN_GAIN_M
        if sign > 0:
            kind = "climb" if big else "rise"
        else:
            kind = "descent" if big else "drop"
        found.append({"kind": kind, "start_s": pts[i][2], "end_s": pts[j][2], "source": "CycloTron"})
    return sorted(found, key=lambda f: f["start_s"])


def with_climbpro(found: list[dict], climbpro: list[tuple[int, int]]) -> list[dict]:
    """ClimbPro's climbs first; a found climb or rise overlapping one is part of it; anything else overlapping is
    cut back to the climb's edge."""
    garmin = [{"kind": "climb", "start_s": a, "end_s": b, "source": "ClimbPro"} for a, b in climbpro if b > a]
    out = list(garmin)
    for f in found:
        overlaps = [g for g in garmin if f["start_s"] < g["end_s"] and g["start_s"] < f["end_s"]]
        if not overlaps:
            out.append(f)
        elif f["kind"] not in UPHILL:
            start = max([f["start_s"], *[g["end_s"] for g in overlaps if g["start_s"] <= f["start_s"]]])
            end = min([f["end_s"], *[g["start_s"] for g in overlaps if g["end_s"] >= f["end_s"]]])
            if end > start:
                out.append({**f, "start_s": start, "end_s": end})
    return sorted(out, key=lambda s: s["start_s"])


# ---------- splitting the activity ----------


def _fill(features: list[dict], length: int, stops: list[dict]) -> list[dict]:
    """Features plus the flat stretches between them; stops with width (standing still, timer running) cut the
    flats as sections of their own."""
    cuts = sorted(
        [{"kind": "stop", "start_s": s["at_s"], "end_s": s["at_s"] + s["width_s"]} for s in stops if s["width_s"]]
        + features,
        key=lambda s: s["start_s"],
    )
    out, at = [], 0
    for c in cuts:
        if c["start_s"] < at:  # a stop inside a feature stays a marker in it
            continue
        if c["start_s"] > at:
            out.append({"kind": "flat", "start_s": at, "end_s": c["start_s"]})
        out.append(c)
        at = c["end_s"]
    if at < length:
        out.append({"kind": "flat", "start_s": at, "end_s": length})
    return [s for s in out if s["end_s"] > s["start_s"]]


def _laps(starts: list[int], length: int, noun: str) -> list[dict]:
    edges = [*sorted(set(starts)), length]
    return [
        {"kind": noun, "number": n, "start_s": a, "end_s": b}
        for n, (a, b) in enumerate(zip(edges, edges[1:], strict=False), start=1)
        if b > a
    ]


def _blocks(inputs: Inputs, length: int) -> list[dict]:
    power, hr = inputs.series.get("power"), inputs.series.get("hr")
    blocks = steady_blocks.find(power or [], hr or [], inputs.ftp)
    features = [
        {"kind": "steady", "level": b["level"], "start_s": b["start_s"], "end_s": b["start_s"] + b["duration_s"]}
        for b in blocks
    ]
    kept, at = [], 0
    for f in features:  # Z2 and quality blocks can overlap: the earlier one keeps the seconds
        if f["start_s"] >= at:
            kept.append(f)
            at = f["end_s"]
    out, at = [], 0
    for f in kept:
        if f["start_s"] > at:
            out.append({"kind": "unsteady", "start_s": at, "end_s": f["start_s"]})
        out.append(f)
        at = f["end_s"]
    if at < length:
        out.append({"kind": "unsteady", "start_s": at, "end_s": length})
    return out


def spans(inputs: Inputs) -> list[dict]:
    """The ride's sections: climbs, descents, flats and stops along timer time."""
    length = max((len(v) for v in inputs.series.values()), default=0)
    if not length:
        return []
    if inputs.indoor or not inputs.series.get("altitude"):
        if len(inputs.laps) > 1:
            return _laps(inputs.laps, length, inputs.lap_noun)
        if inputs.sport == "cycling" and inputs.ftp:
            return _blocks(inputs, length)
        return [{"kind": "whole", "start_s": 0, "end_s": length}]
    features = with_climbpro(terrain(inputs.series), inputs.climbpro)
    return _fill(features, length, inputs.stops)


# ---------- figures ----------


def parts(inputs: Inputs, length: int) -> list[dict]:
    """By third, or by hour from HOURS_FROM_S (the last hour may be part of one)."""
    if length < 3:
        return []
    if length >= HOURS_FROM_S:
        edges = [*range(0, length, 3600), length]
        name = "hour"
    else:
        edges = [round(length * k / 3) for k in range(4)]
        name = "third"
    return [
        {"part": name, "number": n, **figures(inputs, a, b)}
        for n, (a, b) in enumerate(zip(edges, edges[1:], strict=False), start=1)
        if b > a
    ]


def _place(at: int, found: list[dict]) -> int | None:
    for n, s in enumerate(found, start=1):
        if s["start_s"] <= at < s["end_s"]:
            return n
    return len(found) if found and at == found[-1]["end_s"] else None


def build(inputs: Inputs) -> dict:
    """{sections, parts, stops}: sections in time order with their figures, efforts and halts placed in them."""
    found = spans(inputs)
    length = max((len(v) for v in inputs.series.values()), default=0)
    sections = []
    for n, sp in enumerate(found, start=1):
        sec = {**sp, **figures(inputs, sp["start_s"], sp["end_s"]), "index": n, "efforts": [], "pauses": 0}
        sections.append(sec)
    for e_no, e in enumerate(inputs.efforts, start=1):
        n = _place(e["start_s"], sections)
        if n:
            sections[n - 1]["efforts"].append(e_no)
    for p in inputs.pauses:
        n = _place(p, sections)
        if n:
            sections[n - 1]["pauses"] += 1
    stops = []
    for st in inputs.stops:
        n = _place(st["at_s"], sections)
        stops.append({**st, "section": n})
    return {"sections": sections, "parts": parts(inputs, length), "stops": stops}
