"""One line chart for the figure history page, drawn on the server as v1's card charts were (v1 report_chart.py,
card_parts.py, cardchart.js; rewritten for v2, JP 11 Dec).

- y axis: about 4 steps of round values (1, 2, 2.5 or 5 times a power of ten) in a narrow column; the unit sits
  once in the page heading, not on every tick, to keep the column narrow.
- x axis: 5 dates spread evenly across the period; month and year when the period is over 6 months.
- cursor: static/chart.js moves a line to the nearest point under the mouse, finger or arrow keys, with a pop-out
  of that point's date and value. The dated table under the chart stays the text version.

Display only: the points come in already worked out by the other modules.
"""

import math
from datetime import date

WIDTH, HEIGHT = 320, 120  # the drawing box; the SVG stretches to the column
TICKS = 4
X_LABELS = 5
LONG_PERIOD_DAYS = 183  # past this the x labels show month and year
MAX_DOTS = 60  # more points than this and the line alone reads better
MIN_SPAN = 4  # and at least 4 units, so a line at 0 gets whole-number ticks
SMALL_MIN_SPAN = 0.2  # small-scale figures (efficiency factor ~0.5-2.0) need a tighter minimum axis span
MIN_SPAN_SHARE = 0.05  # a flat or nearly flat line gets an axis at least 5% of its value tall (Choice: readable ticks)


def nice_ticks(low: float, high: float, count: int = TICKS) -> list[float]:
    """Round axis values from at or below `low` to at or above `high`, about `count` steps apart (v1 report_chart)."""
    if high <= low:
        high = low + 1
    raw = (high - low) / count
    magnitude = 10 ** math.floor(math.log10(raw))
    step = next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw)
    value, ticks = math.floor(low / step) * step, []
    while value <= math.ceil(high / step) * step + step / 1000:
        ticks.append(round(value, 6))
        value += step
    return ticks


def tick_text(value: float) -> str:
    return f"{value:g}" if value != int(value) else str(int(value))


def date_text(day: date, long: bool) -> str:
    return day.strftime("%b %y") if long else f"{day.day} {day.strftime('%b')}"


def value_text(value: float, unit: str, places: int = 1) -> str:
    if places == 0:
        shown = str(round(value))
    elif places >= 2:
        shown = f"{value:.{places}f}"
    else:
        shown = f"{value:.1f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)
    return f"{shown} {unit}".strip()


def build(
    points: list[tuple[date, float]], start: date, end: date, steps: bool, unit: str, places: int = 1
) -> dict | None:
    """The chart for points dated from start to end: SVG path and grid, axis labels, a dot per point (so a figure
    set once, or set today, still shows), and the cursor's points.
    Steps: a value set by someone holds until the next one, drawn flat then straight up or down."""
    if not points:
        return None
    first, last = min(start, points[0][0]), max(end, points[-1][0])
    span = max((last - first).days, 1)
    low, high = min(v for _, v in points), max(v for _, v in points)
    least = max(abs(high) * MIN_SPAN_SHARE, SMALL_MIN_SPAN if places >= 2 else MIN_SPAN)
    if high - low < least:  # one value, or values a hair apart: centre them in a readable axis
        middle = (low + high) / 2
        low, high = middle - least / 2, middle + least / 2
    ticks = nice_ticks(low, high)
    low, high = ticks[0], ticks[-1]

    def x(day: date) -> float:
        return round(WIDTH * (day - first).days / span, 1)

    def y(value: float) -> float:
        return round(HEIGHT - HEIGHT * (value - low) / ((high - low) or 1), 1)

    parts = []
    for n, (day, value) in enumerate(points):
        if n == 0:
            parts.append(f"M{x(day)},{y(value)}")
        else:
            parts.append(f"H{x(day)}V{y(value)}" if steps else f"L{x(day)},{y(value)}")
    if steps:
        parts.append(f"H{x(last)}")
    grid = " ".join(f"M0,{y(t)}H{WIDTH}" for t in ticks)
    long = span > LONG_PERIOD_DAYS
    days = (last - first).days  # 0 when every point is today: one label, never a date past the end
    picks = sorted({round(i * days / (X_LABELS - 1)) for i in range(X_LABELS)})
    xs = [date_text(date.fromordinal(first.toordinal() + d), long) for d in picks]
    cursor = [{"x": round(x(day) / WIDTH, 4), "date": date_text(day, False) + (f" {day.year}" if long else ""),
               "value": value_text(value, unit, places)} for day, value in points]  # fmt: skip
    return {"viewbox": f"0 0 {WIDTH} {HEIGHT}", "path": " ".join(parts), "grid": grid, "dots": [] if len(points) > MAX_DOTS else
            [(round(100 * x(d) / WIDTH, 2), round(100 * y(v) / HEIGHT, 2)) for d, v in points],
            "ys": [tick_text(t) for t in reversed(ticks)], "xs": xs, "cursor": cursor}  # fmt: skip
