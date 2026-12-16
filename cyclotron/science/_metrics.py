"""The app's own figures from timer-time series (_timeline.py). Pure maths: no database or web code.

v2 works out NP itself from the recorded power (JP, D2 Part B 1) and never uses Garmin's estimates. The
standard formulas (v1's, kept):

- best efforts (mean-maximal power) for fixed durations, on timer time
- variability index = Garmin's normalised power / Garmin's average power (cycling_figures in processing.py)
- efficiency factor = Garmin's normalised power / Garmin's average heart rate
- heart rate drift (Pw:HR decoupling) = change in efficiency factor from the first half of timer time
  to the second
- durability = best 5 and 20 minute power after a given amount of work per kg of body weight (kJ/kg)
- last-hour durability = watts at the ride's own heart rate of minutes 15 to 75, then in the last hour
- TSS and IF from Garmin's normalised power and timer time with CycloTron's FTP for the day (never Garmin's)
- max heart rate held for 5 seconds
- heart rate minutes = every whole minute of timer time with its average heart rate and power, used for
  watts at a set heart rate (Endurance-tagged rides only, see progress.py)

Series hold None where there is no data. Window averages use the seconds that have a value, and a window
counts only when at least half of it has one (timeline.MIN_COVERAGE, JP 26 Nov).
"""

from statistics import median

from cyclotron.science._timeline import mean, window_means

# One list used everywhere (D2 section 5, Part B 3): v1's 18 durations plus 3, 7 and 12 minutes, which feed CP.
# Durability's 5 and 20 minutes are a different figure (DURABILITY_SECONDS).
BEST_EFFORT_SECONDS = [1, 2, 5, 10, 15, 20, 30, 60, 120, 180, 300, 420, 600, 720, 1200, 1800, 3600, 7200, 14400,
                       18000, 21600]  # fmt: skip
DURABILITY_KJ_PER_KG = [10, 15, 20, 30, 40]
DURABILITY_SECONDS = [300, 1200]
NP_WINDOW_S = 30


def best_mean(values: list, seconds: int) -> tuple[float, int] | None:
    """Best window mean and the index it starts at, or None."""
    if len(values) < seconds:
        return None
    best = None
    for i, m in enumerate(window_means(values, seconds)):
        if m is not None and (best is None or m > best[0]):
            best = (m, i)
    return best


def best_efforts_at(power: list) -> dict[int, tuple[int, int]]:
    """Best mean power per duration, with the index (second of timer time) it starts at."""
    out = {}
    for seconds in BEST_EFFORT_SECONDS:
        found = best_mean(power, seconds)
        if found is None:
            if len(power) < seconds:
                break
            continue
        out[seconds] = (round(found[0]), found[1])
    return out


def normalized_power(power: list, moving: list[bool] | None = None) -> float | None:
    """30-second rolling average, fourth power, mean, fourth root. With `moving` (D2 section 2, intervals.icu's
    method), `power` is the whole stream including stopped seconds, and only windows ending on a moving second
    go into the mean; coasting zeros while moving count."""
    means = window_means(power, NP_WINDOW_S)
    if moving is not None:
        means = [m for i, m in enumerate(means) if moving[i + NP_WINDOW_S - 1]]
    rolling = [m for m in means if m is not None]
    if not rolling:
        return None
    return (sum(r**4 for r in rolling) / len(rolling)) ** 0.25


def hr_drift(power: list, hr: list) -> float | None:
    """Pw:HR decoupling in percent: positive means heart rate rose relative to power. Needs 20 minutes."""
    if len(power) < 1200 or len(hr) != len(power):
        return None
    half = len(power) // 2
    efs = []
    for p, h in ((power[:half], hr[:half]), (power[half:], hr[half:])):
        np_, hr_mean = normalized_power(p), mean(h)
        if not np_ or not hr_mean:
            return None
        efs.append(np_ / hr_mean)
    return round((efs[0] - efs[1]) / efs[0] * 100, 1)


def durability(power: list, weight_kg: float | None, cp: float | None = None) -> dict[int, dict]:
    """Best 5 and 20 minute power after each amount of work per kg already done (no-data seconds add no work),
    and the kJ/kg of that prior work done above CP when CP is known (D2 section 8). No weight, no figures."""
    out: dict[int, dict] = {}
    if not weight_kg:
        return out
    total, above = 0.0, 0.0
    thresholds = iter(DURABILITY_KJ_PER_KG)
    target = next(thresholds)
    for index, watts in enumerate(power):
        total += (watts or 0) / 1000 / weight_kg
        if cp and watts and watts > cp:
            above += (watts - cp) / 1000 / weight_kg
        while target is not None and total >= target:
            rest = power[index + 1 :]
            bests = {s: round(b[0]) for s in DURABILITY_SECONDS if (b := best_mean(rest, s)) is not None}
            if bests:
                out[target] = bests | ({"above_cp_kj_per_kg": round(above, 2)} if cp else {})
            target = next(thresholds, None)
        if target is None:
            break
    return out


def intensity(np_w: float | None, timer_s: float | None, ftp_w: int | None) -> tuple[float, float] | None:
    """(TSS, IF): IF = NP / FTP; TSS = timer hours x IF squared x 100."""
    if not np_w or not timer_s or not ftp_w:
        return None
    factor = np_w / ftp_w
    return round(timer_s / 3600 * factor * factor * 100, 1), round(factor, 3)


LAST_HOUR_MIN_S = 3 * 3600
LAST_HOUR_BAND_BPM = 4  # as watts at set HR (progress.WHR_BAND_BPM)


def last_hour(minutes: list[tuple[int, int]], timer_s: float) -> dict | None:
    """Rides of 3 hours or more: the median heart rate of minutes 15 to 75 is the reference; watts = median power
    of the minutes within 4 bpm of it, early (minutes 15 to 75) and in the last hour. minutes: hr_minutes() of the
    ride, (minute of timer time, (heart rate, power))."""
    if timer_s < LAST_HOUR_MIN_S:
        return None
    total = int(timer_s // 60)
    early = [(h, p) for m, (h, p) in minutes if 15 <= m < 75]
    late = [(h, p) for m, (h, p) in minutes if m >= total - 60]
    if not early or not late:
        return None
    reference = round(median(h for h, _ in early))
    early_w = [p for h, p in early if abs(h - reference) <= LAST_HOUR_BAND_BPM]
    late_w = [p for h, p in late if abs(h - reference) <= LAST_HOUR_BAND_BPM]
    if len(early_w) < 5 or len(late_w) < 5:
        return None
    e, lw = round(median(early_w)), round(median(late_w))
    if e <= 0:
        return None
    return {"reference_hr_bpm": reference, "early_w": e, "late_w": lw, "change_pct": round((lw - e) / e * 100, 1)}


def max_hr_5s(hr: list) -> int | None:
    """The highest 5-second average heart rate, or None without heart rate."""
    found = best_mean(hr, 5)
    return round(found[0]) if found else None


def hr_minutes(power: list, hr: list) -> list[tuple[int, tuple[int, int]]]:
    """(minute of timer time, (heart rate, power)) for every whole minute with heart rate for at least 50 seconds
    and power for at least half of it."""
    out = []
    for a in range(0, len(power) - 59, 60):
        h = [x for x in hr[a : a + 60] if x]
        p = mean(power[a : a + 60])
        if len(h) < 50 or p is None:
            continue
        out.append((a // 60, (round(sum(h) / len(h)), round(p))))
    return out


def percentile(values: list[float], share: float) -> float:
    """Linear-interpolation percentile of `values` at `share` in [0, 1]."""
    ordered = sorted(values)
    pos = (len(ordered) - 1) * share
    lower = int(pos)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (pos - lower)
