"""Watts at a set heart rate, EF and the fitness line (v1 progress.py and trends.py; D2 section 16)."""

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import median

from cyclotron.science import api as science
from cyclotron.trends._history import History

WHR_WINDOW_DAYS = 28
WHR_BAND_BPM = 4
WHR_MIN_BLOCKS = 5
SUGGEST_AFTER_RIDES = 5
EF_RIDES = 6
BASELINE_DAYS = 42
BASELINE_MIN_RIDES = 5
COLOUR_PCT = 3.0
COLOUR_LOOKBACK_DAYS = 7


def set_hr_on(override: float | None, max_hr: int | None) -> int | None:
    """The set heart rate in force: the athlete's own, else the middle of HR Z2's floors from max HR, half-up."""
    if override:
        return int(override)
    if not max_hr:
        return None
    floors = science.hr_floors(max_hr)
    return (floors[1] + floors[2] + 1) // 2


def watts_at(blocks: list[list[int]], set_hr: int) -> int | None:
    """Median watts of minutes near the set heart rate; with too few, a straight-line fit through 10 or more."""
    near = [p for h, p in blocks if abs(h - set_hr) <= WHR_BAND_BPM]
    if len(near) >= WHR_MIN_BLOCKS:
        return science.whole(median(near))
    if len(blocks) >= 10:
        hrs = [h for h, _ in blocks]
        mean_h = sum(hrs) / len(hrs)
        spread = sum((h - mean_h) ** 2 for h in hrs)
        if spread / len(hrs) >= 9:  # at least about 3 bpm of spread to fit a line
            mean_p = sum(p for _, p in blocks) / len(blocks)
            slope = sum((h - mean_h) * (p - mean_p) for h, p in blocks) / spread
            if slope > 0:
                return science.whole(mean_p + slope * (set_hr - mean_h))
    return None


def suggested_hr(h: History) -> int | None:
    """A set heart rate suggested from the athlete's Endurance minutes, or None too early."""
    rides = [r for r in h.endurance if r.minutes]
    if len(rides) < SUGGEST_AFTER_RIDES:
        return None
    return science.whole(median(m[0] for r in rides for m in r.minutes))


def whr_on(h: History, day: date, set_hr: int | None, since: date | None = None) -> int | None:
    if not set_hr:
        return None
    start = day - timedelta(days=WHR_WINDOW_DAYS - 1)
    if since is not None:
        start = max(start, since)
    return watts_at([b for r in h.endurance if start <= r.day <= day for b in r.minutes], set_hr)


def ef_on(h: History, day: date, since: date | None = None) -> float | None:
    rides = [r.ef for r in h.endurance if r.day <= day and r.ef and (since is None or r.day >= since)]
    return round(median(rides[-EF_RIDES:]), 2) if rides else None


@dataclass
class Baseline:
    ef: float | None
    whr: int | None
    whr_set_hr: int | None


def baseline_start(h: History, breaks: list[dict], day: date) -> date | None:
    """The first Endurance ride after the athlete's last training break ended (or their first one)."""
    after = max((date.fromisoformat(b["end_date"]) for b in breaks if b["kind"] == "training_break"
                 and date.fromisoformat(b["end_date"]) < day), default=None)  # fmt: skip
    rides = [r.day for r in h.endurance if r.day <= day and (after is None or r.day > after)]
    return rides[0] if rides else None


def baseline(h: History, start: date, day: date, set_hr: int | None, whr_since: date) -> Baseline | None:
    end = start + timedelta(days=BASELINE_DAYS - 1)
    if day < end:
        return None
    rides = [r for r in h.endurance if start <= r.day <= end]
    if len(rides) < BASELINE_MIN_RIDES:
        return None
    efs = [r.ef for r in rides if r.ef]
    whr = None
    whr_end = whr_since + timedelta(days=BASELINE_DAYS - 1)
    if set_hr and day >= whr_end:
        whr = watts_at([b for r in h.endurance if whr_since <= r.day <= whr_end for b in r.minutes], set_hr)
    return Baseline(round(median(efs), 2) if efs else None, whr, set_hr)


def fitness_pct(base: Baseline | None, ef: float | None, whr: int | None) -> float | None:
    if base is None:
        return None
    parts = []
    if base.ef and ef:
        parts.append((ef / base.ef - 1) * 100)
    if base.whr and whr:
        parts.append((whr / base.whr - 1) * 100)
    return round(sum(parts) / len(parts), 1) if parts else None


def colour(h: History, day: date, pct: float | None, week_before: float | None, base: Baseline | None) -> str | None:
    if pct is None:
        return None
    if week_before is None or base is None or not base.ef or abs(pct - week_before) <= COLOUR_PCT:
        return "grey"
    last_two = [r for r in h.endurance if r.day <= day and r.ef][-2:]
    if len(last_two) < 2:
        return "grey"
    own = [(r.ef / base.ef - 1) * 100 for r in last_two]
    if pct > week_before and all(x > week_before for x in own):
        return "green"
    if pct < week_before and all(x < week_before for x in own):
        return "red"
    return "grey"
