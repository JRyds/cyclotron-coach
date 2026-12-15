"""Climbs the app finds itself when the file has no ClimbPro (D2 section 5).

D2's climb rule (not checked against Garmin's own documentation): at least 500 m long, average at least 3%,
climb score (grade % x length m) over 1,500, categorised Cat 4 over 8,000, Cat 3 16,000, Cat 2 32,000,
Cat 1 64,000, HC 80,000. It only names climbs when the file has no ClimbPro; short rises of 10 m or more at
3% or steeper still get their own terrain sections. Altitude is smoothed first with a 3 m hysteresis (D2 Choice, GoldenCheetah's elevation
smoothing): a climb is a rise between two turning points of the smoothed profile.
"""

HYSTERESIS_M = 3.0
MIN_LENGTH_M = 500.0
MIN_GRADE_PCT = 3.0
MIN_SCORE = 1500.0
CATEGORIES = ((80000, "HC"), (64000, "Cat 1"), (32000, "Cat 2"), (16000, "Cat 3"), (8000, "Cat 4"))


def turning_points(altitude: list[float]) -> list[int]:
    """Indexes of the profile's turning points, ignoring wiggles smaller than the hysteresis."""
    n = len(altitude)
    if n < 2:
        return list(range(n))
    pivots, trend, low, high, ext = [0], 0, 0, 0, 0
    for i in range(1, n):
        a = altitude[i]
        if trend == 0:
            low = i if a < altitude[low] else low
            high = i if a > altitude[high] else high
            if a - altitude[low] >= HYSTERESIS_M:
                trend, ext = 1, i
                if low:
                    pivots.append(low)
            elif altitude[high] - a >= HYSTERESIS_M:
                trend, ext = -1, i
                if high:
                    pivots.append(high)
        elif trend == 1:
            if a > altitude[ext]:
                ext = i
            elif altitude[ext] - a >= HYSTERESIS_M:
                pivots.append(ext)
                trend, ext = -1, i
        else:
            if a < altitude[ext]:
                ext = i
            elif a - altitude[ext] >= HYSTERESIS_M:
                pivots.append(ext)
                trend, ext = 1, i
    if trend and ext != pivots[-1]:
        pivots.append(ext)
    return pivots


def category(score: float) -> str | None:
    return next((name for floor, name in CATEGORIES if score > floor), None)


def find(distance: list, altitude: list) -> list[dict]:
    """Climbs by D2's rule from per-second distance (m) and altitude (m); seconds without either are skipped."""
    pts = [
        (i, d, a) for i, (d, a) in enumerate(zip(distance, altitude, strict=False)) if d is not None and a is not None
    ]
    if len(pts) < 2:
        return []
    turns = turning_points([a for _, _, a in pts])
    out = []
    for p, q in zip(turns, turns[1:], strict=False):
        (i0, d0, a0), (i1, d1, a1) = pts[p], pts[q]
        length, gain = d1 - d0, a1 - a0
        if gain <= 0 or length < MIN_LENGTH_M:
            continue
        grade = gain / length * 100
        score = grade * length
        if grade < MIN_GRADE_PCT or score <= MIN_SCORE:
            continue
        out.append({"start_s": i0, "end_s": i1, "length_m": round(length), "gain_m": round(gain),
                    "grade_pct": round(grade, 1), "score": round(score), "category": category(score)})  # fmt: skip
    return out
