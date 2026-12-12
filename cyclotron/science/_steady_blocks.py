"""Steady blocks: where heart rate settles on a ride, for watts per beat per level (P2 design note 2.3, FIG-012,
D0058). Pure maths on timer-time series: no database or web code. Cycling sessions with power, heart rate and an
FTP for the day only (D0032).

Rules (Claude's to settle, METHOD.md 3.4, set in the design note):
- 30-second power: the mean of the 30 seconds of timer time centred on each second (15 before, 14 after). A
  centred window puts a block's edges where the effort starts and ends; a trailing one (Garmin's display) would
  run each block about 15 seconds past the end of the effort and pull the easy seconds after it into the average.
- A Z2 block is a stretch where 30-second power stays in power Z2 (app/zones.py). A quality block is a stretch
  where it stays between 76 and 105% of FTP. A stretch ends when 30-second power leaves its band for more than
  30 seconds; the block runs from its first to its last second in the band.
- A quality block's level comes from its measured average power: sweet spot 88-94% of FTP (TrainingPeaks' and
  TrainerRoad's definition), otherwise tempo (76-87%) or threshold (95-105%).
- Shortest blocks: Z2 10 minutes, tempo and sweet spot 3 minutes, threshold 5 minutes.
- Measured from minute 2: average power and heart rate from 120 s into the block to its end, over the seconds
  with a value; heart rate must be present for 90% of those seconds, or the block isn't kept.
"""

from cyclotron.science import _zones as zones

ROLLING_S = 30
LEAVE_S = 30  # a stretch ends after more than this long out of its band
MEASURED_FROM_S = 120
HR_COVERAGE = 0.9
QUALITY_BAND = (76, 105)  # % of FTP
SWEET_SPOT = (88, 94)  # % of FTP
THRESHOLD_FROM_PCT = 95
MIN_S = {"z2": 600, "tempo": 180, "sweet_spot": 180, "threshold": 300}


def centred(values: list, window: int) -> list[float | None]:
    """Mean of the window centred on each second, over the seconds with a value; None where under half of the
    window's seconds inside the session have one."""
    total, count = [0.0], [0]
    for v in values:
        total.append(total[-1] + (v if v is not None else 0))
        count.append(count[-1] + (v is not None))
    before = window // 2
    out: list[float | None] = []
    for i in range(len(values)):
        a, b = max(0, i - before), min(len(values), i - before + window)
        n = count[b] - count[a]
        out.append((total[b] - total[a]) / n if n and n >= (b - a) * 0.5 else None)
    return out


def stretches(inside: list[bool], leave_s: int = LEAVE_S) -> list[tuple[int, int]]:
    """[start, end) of each stretch: from a second in the band to the last one before more than leave_s out."""
    out = []
    start = last = None
    for i, flag in enumerate(inside):
        if flag:
            if start is None:
                start = i
            elif i - last - 1 > leave_s:
                out.append((start, last + 1))
                start = i
            last = i
    if start is not None:
        out.append((start, last + 1))
    return out


def _measured(power: list, hr: list, start: int, end: int) -> tuple[float, float] | None:
    a = start + MEASURED_FROM_S
    if a >= end:
        return None
    watts = [w for w in power[a:end] if w is not None]
    beats = [h for h in hr[a:end] if h]
    if not watts or len(beats) < HR_COVERAGE * (end - a):
        return None
    avg_w = sum(watts) / len(watts)
    return (avg_w, sum(beats) / len(beats)) if avg_w > 0 else None


def quality_level(avg_w: float, ftp: int) -> str | None:
    """The quality level of a steady block from its power against FTP, or None outside the band."""
    pct = avg_w / ftp * 100
    if pct < QUALITY_BAND[0] or pct > QUALITY_BAND[1]:
        return None
    if SWEET_SPOT[0] <= pct <= SWEET_SPOT[1]:
        return "sweet_spot"
    return "threshold" if pct >= THRESHOLD_FROM_PCT else "tempo"


def find(power: list, hr: list, ftp: int | None) -> list[dict]:
    """Steady blocks in time order: {level, start_s, duration_s, measured_from_s, avg_power_w, avg_hr_bpm}."""
    if not ftp or not power or not hr or len(hr) != len(power):
        return []
    rolling = centred(power, ROLLING_S)
    low, high = ftp * QUALITY_BAND[0] / 100, ftp * QUALITY_BAND[1] / 100
    z2 = [r is not None and zones.power_zone(r, ftp) == 2 for r in rolling]
    quality = [r is not None and low <= r <= high for r in rolling]
    found = []
    for flags, kind in ((z2, "z2"), (quality, "quality")):
        for start, end in stretches(flags):
            measured = _measured(power, hr, start, end)
            if measured is None:
                continue
            avg_w, avg_hr = measured
            level = "z2" if kind == "z2" else quality_level(avg_w, ftp)
            if level is None or end - start < MIN_S[level]:
                continue
            found.append(
                {
                    "level": level,
                    "start_s": start,
                    "duration_s": end - start,
                    "measured_from_s": MEASURED_FROM_S,
                    "avg_power_w": round(avg_w, 1),
                    "avg_hr_bpm": round(avg_hr, 1),
                }
            )
    return sorted(found, key=lambda b: b["start_s"])
