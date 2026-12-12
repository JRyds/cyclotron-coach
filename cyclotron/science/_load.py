"""Training load (D2 section 4; v1 load.py for TRIMP).

TRIMP is summed second by second over timer time with heart rate (TRIMPc, v1's Choice):
    HRr = (HR - resting HR) / (max HR - resting HR), kept between 0 and 1
    each second adds (1/60) x HRr x a x e^(b HRr); men a 0.64 b 1.92, women a 0.86 b 1.67
Resting HR is the mean of the 7 days ending on the activity's day, with at least 3 readings (D2, Part B 2).
Fitness and fatigue are TrainingPeaks' exponentially weighted averages (42 and 7 days) on daily TRIMP;
form today = fitness yesterday - fatigue yesterday. Session RPE = RPE x minutes (Haddad 2017).
"""

import math
from datetime import date, timedelta

WEIGHTING = {"male": (0.64, 1.92), "female": (0.86, 1.67)}  # Banister's k = a x e^(b HRr)
RESTING_DAYS = 7
RESTING_MIN_READINGS = 3
FITNESS_DAYS = 42
FATIGUE_DAYS = 7


def trimp(hr: list, max_hr: int | None, resting_hr: float | None, sex: str | None) -> float | None:
    """TRIMP of one session from its timer-time heart rate (None where there's none)."""
    if not max_hr or not resting_hr or sex not in WEIGHTING:
        return None
    if resting_hr >= max_hr:
        raise ValueError(f"resting HR {resting_hr} is not below max HR {max_hr}")
    a, b = WEIGHTING[sex]
    reserve = max_hr - resting_hr
    total = 0.0
    seen = False
    for h in hr:
        if not h:
            continue
        seen = True
        ratio = min(1.0, max(0.0, (h - resting_hr) / reserve))
        total += ratio * a * math.exp(b * ratio) / 60
    return round(total, 1) if seen else None


def resting_hr_7d(readings: dict[date, int], day: date) -> float | None:
    """Mean resting HR of the 7 days ending on `day`, or None with fewer than 3 readings (TRIMP then waits)."""
    found = [readings[d] for i in range(RESTING_DAYS) if (d := day - timedelta(days=i)) in readings and readings[d]]
    if len(found) < RESTING_MIN_READINGS:
        return None
    return round(sum(found) / len(found), 1)


def fitness_fatigue_form(daily: list[tuple[date, float]], start: tuple[float, float] = (0.0, 0.0)) -> list[dict]:
    """Day by day from consecutive (day, load) pairs: fitness (42), fatigue (7) and form (yesterday's
    fitness minus yesterday's fatigue). A day with no load must still be in the list with 0."""
    fitness, fatigue = start
    out = []
    for day, load in daily:
        form = fitness - fatigue
        fitness += (load - fitness) / FITNESS_DAYS
        fatigue += (load - fatigue) / FATIGUE_DAYS
        out.append({"day": day, "fitness": round(fitness, 1), "fatigue": round(fatigue, 1), "form": round(form, 1)})
    return out


def session_rpe(rpe: int | None, minutes: float | None) -> float | None:
    """RPE (1-10) x minutes; shown beside load, never added to it."""
    if not rpe or not minutes:
        return None
    return round(rpe * minutes, 1)
