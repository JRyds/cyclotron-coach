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


def _path(points: list[tuple[date, float]], x, y, steps: bool, last: date) -> str:
    parts = []
    for n, (day, value) in enumerate(points):
        if n == 0:
            parts.append(f"M{x(day)},{y(value)}")
        else:
            parts.append(f"H{x(day)}V{y(value)}" if steps else f"L{x(day)},{y(value)}")
    if steps and points:
        parts.append(f"H{x(last)}")
    return " ".join(parts)


def build(
    points: list[tuple[date, float]],
    start: date,
    end: date,
    steps: bool,
    unit: str,
    places: int = 1,
    extra: list[tuple[str, str, bool, list[tuple[date, float]]]] | None = None,
    main_label: str = "",
    goal: tuple[str, float] | None = None,
) -> dict | None:
    """The chart for points dated from start to end: SVG path and grid, optional overlay lines (trend / usual /
    multi-series), optional horizontal goal target line, a dot per point when sparse, and the cursor's points.
    Steps: a value set by someone holds until the next one, drawn flat then straight up or down."""
    if not points:
        return None
    overlays = [(lbl, col, dash, pts) for lbl, col, dash, pts in (extra or []) if pts]
    all_pts = points + [p for _, _, _, pts in overlays for p in pts]
    first, last = min(start, min(d for d, _ in all_pts)), max(end, max(d for d, _ in all_pts))
    span = max((last - first).days, 1)
    vals = [v for _, v in all_pts] + ([goal[1]] if goal is not None else [])
    low, high = min(vals), max(vals)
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

    main_path = _path(points, x, y, steps, last)
    lines = [{"path": _path(pts, x, y, False, last), "stroke": col, "dashed": dash} for _, col, dash, pts in overlays]
    goal_line = {"path": f"M0,{y(goal[1])}H{WIDTH}", "label": goal[0]} if goal is not None else None
    key = (
        (
            [{"label": main_label or "Value", "color": "var(--accent)", "dashed": False, "cls": ""}]
            + [
                {"label": lbl, "color": col, "dashed": dash, "cls": "k-dash" if dash else ""}
                for lbl, col, dash, _ in overlays
            ]
            + (
                [{"label": goal[0], "color": "var(--text)", "dashed": True, "cls": "k-goal"}]
                if goal is not None
                else []
            )
        )
        if (overlays or goal is not None)
        else []
    )
    grid = " ".join(f"M0,{y(t)}H{WIDTH}" for t in ticks)
    long = span > LONG_PERIOD_DAYS
    days = (last - first).days  # 0 when every point is today: one label, never a date past the end
    picks = sorted({round(i * days / (X_LABELS - 1)) for i in range(X_LABELS)})
    xs = [date_text(date.fromordinal(first.toordinal() + d), long) for d in picks]
    by_day = [(lbl, dict(pts)) for lbl, _, _, pts in overlays]
    cursor = []
    for day, value in points:
        item = {"x": round(x(day) / WIDTH, 4), "date": date_text(day, False) + (f" {day.year}" if long else ""),
                "value": f"{main_label} {value_text(value, unit, places)}".strip() if overlays and main_label else value_text(value, unit, places)}  # fmt: skip
        extras = [f"{lbl} {value_text(m[day], unit, places)}" for lbl, m in by_day if day in m]
        if extras:
            item["extra"] = extras
        cursor.append(item)
    multi_solid = any(not dash for _, _, dash, _ in overlays)
    show_dots = len(points) <= MAX_DOTS and not (multi_solid and len(points) > 15)
    return {"viewbox": f"0 0 {WIDTH} {HEIGHT}", "path": main_path, "lines": lines, "goal": goal_line, "key": key,
            "grid": grid,
            "dots": [(round(100 * x(d) / WIDTH, 2), round(100 * y(v) / HEIGHT, 2)) for d, v in points] if show_dots else [],
            "ys": [tick_text(t) for t in reversed(ticks)], "xs": xs, "cursor": cursor}  # fmt: skip
