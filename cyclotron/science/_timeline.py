"""Timer time: a session's records as one value per second of timer-on time (docs/archive/ACTIVITY_DESIGN.md 9.2).

The one place records become series for calculation. No database or web code here.

Rules agreed with JP 26 Nov:
- Paused time comes only from Garmin's timer events (event `timer`): start turns the timer on; stop, stop_all,
  stop_disable and stop_disable_all turn it off. A session with no timer events runs from its first record to
  its last.
- Between records the last value carries on (smart recording writes a record when something changes). A record
  without a field is no data for that field until a record with the field comes in. It is never zero.
- Averages over a window use the seconds that have a value, and a window counts only when at least half of its
  seconds have one (JP 26 Nov).
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

TIMER_EVENT = 0
TIMER_ON = {0}  # start
TIMER_OFF = {1, 4, 8, 9}  # stop, stop_all, stop_disable, stop_disable_all
MIN_COVERAGE = 0.5

# Series for calculation. Speed and altitude are Garmin's enhanced fields: Garmin's SDK expands the record's
# speed and altitude components into enhanced_speed and enhanced_altitude (FIT profile), so the plain columns are
# blank on every file (found 27 Nov; 0.9.3 read the plain ones, which nothing calculated with).
FIELDS = {
    "power": "power_w",
    "hr": "heart_rate_bpm",
    "cadence": "cadence_rpm",
    "speed": "enhanced_speed_mps",
    "altitude": "enhanced_altitude_m",
    "distance": "distance_m",
}

# Extra series for the activity page's charts and map (activity_page.py), on the same timer time.
CHART_FIELDS = {
    **FIELDS,
    "lat": "position_lat_semicircles",
    "long": "position_long_semicircles",
    # Running and walking cadence's fractional part, and running dynamics (0.9.11).
    "fractional_cadence": "fractional_cadence_rpm",
    "step_length": "step_length_mm",
    "vertical_ratio": "vertical_ratio_pct",
    "stance_time": "stance_time_ms",
}


def parse_utc(text: str) -> int:
    """Seconds since 1970 from stored UTC text."""
    return int(datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).timestamp())


def utc_text(seconds: int) -> str:
    """Stored UTC text from seconds since 1970."""
    return (datetime(1970, 1, 1, tzinfo=UTC) + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class Timeline:
    """One entry per second of timer-on time. `utc[i]` is the second's UTC time (epoch seconds); `series`
    holds a list per recorded field, None where there is no data."""

    utc: list[int] = field(default_factory=list)
    series: dict[str, list] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.utc)

    def get(self, name: str) -> list | None:
        """A series by name, or None when the activity has none."""
        return self.series.get(name)

    def start_text(self, index: int) -> str:
        """The UTC time of a timer-time second as stored text."""
        return utc_text(self.utc[index])


def timer_spans(events: list[tuple[int, int]], first: int, last: int) -> list[tuple[int, int]]:
    """[start, end) spans of timer-on time from (utc seconds, event_type) timer events, in time order."""
    if not events:
        return [(first, last + 1)]
    ordered = sorted(events)
    # A session whose first timer event is a stop was already running: in a multisport file the start
    # belongs to the session before it.
    spans, on_since = [], (first if ordered[0][1] in TIMER_OFF else None)
    for moment, kind in ordered:
        if kind in TIMER_ON and on_since is None:
            on_since = moment
        elif kind in TIMER_OFF and on_since is not None:
            if moment > on_since:
                spans.append((on_since, moment))
            on_since = None
    if on_since is not None:  # never stopped (a file cut short): runs to the last record
        spans.append((on_since, max(last + 1, on_since + 1)))
    return spans


def timer_offset(spans: list[tuple[int, int]], moment: int) -> int:
    """Seconds of timer-on time before a moment: where it falls on timer time (charts, effort starts)."""
    return sum(max(0, min(moment, end) - start) for start, end in spans if start < moment)


def build(records: list[dict], events: list[tuple[int, int]], fields: dict[str, str] | None = None) -> Timeline:
    """records: dicts with `utc` (epoch seconds) and the fit_record columns named in `fields` (FIELDS unless
    given), in time order. events: the session's timer events as (utc seconds, event_type)."""
    fields = fields or FIELDS
    records = [r for r in records if r.get("utc") is not None]
    if not records:
        return Timeline()
    records.sort(key=lambda r: r["utc"])
    present = [name for name, column in fields.items() if any(r.get(column) is not None for r in records)]
    out = Timeline(series={name: [] for name in present})
    spans = timer_spans(events, records[0]["utc"], records[-1]["utc"])
    i = 0
    for start, end in spans:
        current: dict[str, object] = {name: None for name in present}
        # The value at the start of a stretch is the latest record at or before it within the stretch only:
        # nothing carries across a pause.
        while i < len(records) and records[i]["utc"] < start:
            i += 1
        for second in range(start, end):
            while i < len(records) and records[i]["utc"] <= second:
                for name in present:
                    current[name] = records[i].get(fields[name])
                i += 1
            out.utc.append(second)
            for name in present:
                out.series[name].append(current[name])
    return out


# ---------- window maths on timer time ----------


def _prefix(values: list) -> tuple[list[float], list[int]]:
    total, count = [0.0], [0]
    for v in values:
        total.append(total[-1] + (v if v is not None else 0))
        count.append(count[-1] + (v is not None))
    return total, count


def window_means(values: list, seconds: int) -> list[float | None]:
    """Mean of each window of `seconds` starting at every second (None where the window is too empty or runs
    past the end)."""
    total, count = _prefix(values)
    need = max(1, seconds * MIN_COVERAGE)
    out: list[float | None] = []
    for i in range(len(values) - seconds + 1):
        n = count[i + seconds] - count[i]
        out.append((total[i + seconds] - total[i]) / n if n >= need else None)
    return out


def mean(values: list) -> float | None:
    """The mean of a series, or None when too much of it is missing."""
    found = [v for v in values if v is not None]
    if not found or len(found) < len(values) * MIN_COVERAGE:
        return None
    return sum(found) / len(found)


# ---------- stops on timer time ----------

STOP_MIN_S = 180  # timer pauses or standing still of at least 3 minutes
STILL_KPH = 1.0  # slower than this counts as standing still
JOIN_GAP_S = 60  # stops with less than 60 s moving between them join into one


def utc_at(spans: list[tuple[int, int]], offset: int) -> int:
    """The UTC epoch second corresponding to a timer-time offset."""
    for start, end in spans:
        if offset < end - start:
            return start + offset
        offset -= end - start
    return spans[-1][1] if spans else 0


def find_stops(spans: list[tuple[int, int]], speed_kph: list | None, length: int) -> list[dict]:
    """Stops on timer time: {at_s, seconds, width_s, utc, kind} for timer pauses and standing-still stretches."""
    out = []
    for (_, end), (start, _) in zip(spans, spans[1:], strict=False):
        if start - end >= STOP_MIN_S:
            out.append(
                {
                    "at_s": min(timer_offset(spans, end), max(length - 1, 0)),
                    "seconds": start - end,
                    "width_s": 0,
                    "utc": end,
                    "kind": "paused",
                }
            )
    if speed_kph:
        run = None
        for i, v in enumerate([*speed_kph, STILL_KPH + 1]):
            still = v is not None and v < STILL_KPH
            if still and run is None:
                run = i
            elif not still and run is not None:
                if i - run >= STOP_MIN_S:
                    out.append({"at_s": run, "seconds": i - run, "width_s": i - run, "utc": None, "kind": "still"})
                run = None
    joined: list[dict] = []
    for stop in sorted(out, key=lambda s: s["at_s"]):
        if joined:
            last = joined[-1]
            gap = stop["at_s"] - (last["at_s"] + last["width_s"])
            if gap < JOIN_GAP_S:
                last["seconds"] += max(gap, 0) + stop["seconds"]
                last["width_s"] = max(last["width_s"], stop["at_s"] + stop["width_s"] - last["at_s"])
                last["kind"] = "still" if "still" in (last["kind"], stop["kind"]) else "paused"
                continue
        joined.append(stop)
    for stop in joined:
        if stop["utc"] is None:
            stop["utc"] = utc_at(spans, stop["at_s"])
    return joined
