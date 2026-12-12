"""Critical power, W' and W' balance (D2 section 7).

- CP test or rides: work = CP x time + W' fitted as a straight line through (time, work) points
  (least squares); CP is the slope, W' the intercept. From rides the points are the best 3, 7 and
  12-minute efforts of the last 90 days (`analysis` picks them).
- W' balance: Skiba 2012's integral form. Above CP, W' is spent second by second; every second spent
  recovers exponentially with tau = 546 x e^(-0.01 x DCP) + 316 s, where DCP is CP minus the average
  power of the seconds below CP. D3 section 6 chose this form over v1's differential one.
"""

import math

CP_TEST_SECONDS = (180, 420, 720)  # 3, 7 and 12 minutes (Karsten 2015)
FROM_RIDES_DAYS = 90
TAU_A, TAU_B, TAU_C = 546.0, 0.01, 316.0  # Skiba 2012


def fit(points: list[tuple[int, float]]) -> dict | None:
    """CP (W) and W' (kJ) from (seconds, average watts) points: least-squares line of work on time.
    Needs at least two different durations, and a positive CP and W'."""
    usable = [(t, w) for t, w in points if t and w]
    if len({t for t, _ in usable}) < 2:
        return None
    n = len(usable)
    mean_t = sum(t for t, _ in usable) / n
    mean_j = sum(t * w for t, w in usable) / n
    slope = sum((t - mean_t) * (t * w - mean_j) for t, w in usable) / sum((t - mean_t) ** 2 for t, _ in usable)
    intercept = mean_j - slope * mean_t
    if slope <= 0 or intercept <= 0:
        return None
    return {"cp": round(slope), "w_prime_kj": round(intercept / 1000, 1)}


def tau(power: list, cp: float) -> float:
    """Skiba's recovery time constant for this ride."""
    below = [w for w in power if w is not None and w < cp]
    dcp = cp - (sum(below) / len(below)) if below else 0.0
    return TAU_A * math.exp(-TAU_B * dcp) + TAU_C


def w_prime_balance(power: list, cp: float, w_prime_j: float) -> list[float]:
    """W' left at the end of each second, in joules (seconds with no data spend nothing)."""
    if not power or not cp or not w_prime_j:
        return []
    decay = math.exp(-1 / tau(power, cp))
    spent, out = 0.0, []
    for w in power:
        spent = spent * decay + max(0.0, (w or 0) - cp)
        out.append(w_prime_j - spent)
    return out


def low_point(balance: list[float], w_prime_j: float) -> dict | None:
    """The lowest W' balance, when, and W' used (kJ and % of W')."""
    if not balance:
        return None
    at = min(range(len(balance)), key=balance.__getitem__)
    used = max(0.0, w_prime_j - balance[at])
    return {"at_s": at, "balance_kj": round(balance[at] / 1000, 1), "used_kj": round(used / 1000, 1),
            "used_pct": round(used / w_prime_j * 100)}  # fmt: skip


def used_in(balance: list[float], w_prime_j: float, start: int, end: int) -> float | None:
    """W' spent within [start, end): the balance just before the effort minus its lowest point inside, in kJ."""
    if not balance or not 0 <= start < end <= len(balance):
        return None
    before = balance[start - 1] if start > 0 else w_prime_j
    return round(max(0.0, before - min(balance[start:end])) / 1000, 1)
