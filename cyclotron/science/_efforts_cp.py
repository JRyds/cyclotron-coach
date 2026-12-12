"""Sustained and maximal efforts from the CP model, and matches (D2 section 5).

For each duration t the CP model gives the most the athlete could hold: W'/t + CP. A stretch whose
average power reaches 100% of that is maximal; 85% or more is sustained (GoldenCheetah's method). The
search runs from the longest duration down to 1 minute and takes the longest qualifying stretch first,
so efforts don't overlap; among stretches of one length, the highest average goes first.
**Choice** (D3): a found stretch is trimmed at both ends to seconds at or above its target, so a hard
effort is not padded with easy riding just because the longer average still qualifies.
Matches (Hunter Allen): at least 20% over FTP for at least 1 minute, found the same way.
"""

import numpy as np

MIN_S = 60  # the 1-minute floor (v1's, matching Allen's match)
SUSTAINED_PCT = 85
MAXIMAL_PCT = 100
MATCH_OVER_FTP = 1.2


def _array(power: list) -> np.ndarray:
    return np.array([w if w is not None else 0.0 for w in power], dtype=float)


def _trim(watts: np.ndarray, start: int, t: int, target) -> tuple[int, int]:
    """Shrink [start, start + t) until both end seconds are at or above the target for its length."""
    end = start + t
    while end - start >= MIN_S:
        need = target(end - start)
        if watts[start] < need:
            start += 1
        elif watts[end - 1] < need:
            end -= 1
        else:
            break
    return start, end - start


def _longest_first(watts: np.ndarray, target, kind_of) -> list[dict]:
    """Non-overlapping stretches whose average reaches target(t), longest first, then highest average."""
    n = len(watts)
    sums = np.concatenate(([0.0], np.cumsum(watts)))
    taken = np.zeros(n, dtype=bool)
    found = []
    for t in range(n, MIN_S - 1, -1):
        means = (sums[t:] - sums[:-t]) / t
        hits = np.nonzero(means >= target(t))[0]
        if not len(hits):
            continue
        used = np.concatenate(([0], np.cumsum(taken)))
        for start in hits[np.argsort(-means[hits], kind="stable")]:
            if used[start + t] - used[start]:
                continue
            a, length = _trim(watts, int(start), t, target)
            avg = (sums[a + length] - sums[a]) / length if length >= MIN_S else 0.0
            if length < MIN_S or avg < target(length) or taken[a : a + length].any():
                continue
            taken[a : a + length] = True
            used = np.concatenate(([0], np.cumsum(taken)))
            found.append({"start_s": a, "duration_s": length, "avg_power_w": round(float(avg)),
                          "kind": kind_of(float(avg), length)})  # fmt: skip
    return sorted(found, key=lambda e: e["start_s"])


def cp_efforts(power: list, cp: float | None, w_prime_kj: float | None) -> list[dict]:
    """Maximal and sustained efforts of 1 minute or more, each with its % of the CP-model limit."""
    if not power or not cp or not w_prime_kj:
        return []
    w_prime = w_prime_kj * 1000

    def limit(t: int) -> float:
        return w_prime / t + cp

    def kind(avg: float, t: int) -> str:
        return "maximal" if avg >= limit(t) * MAXIMAL_PCT / 100 else "sustained"

    found = _longest_first(_array(power), lambda t: limit(t) * SUSTAINED_PCT / 100, kind)
    for effort in found:
        effort["pct_of_limit"] = round(effort["avg_power_w"] / limit(effort["duration_s"]) * 100)
    return found


def matches(power: list, ftp: int | None) -> list[dict]:
    """Stretches of 1 minute or more averaging at least 20% over FTP."""
    if not power or not ftp:
        return []
    found = _longest_first(_array(power), lambda t: ftp * MATCH_OVER_FTP, lambda avg, t: "match")
    for effort in found:
        effort["pct_ftp"] = round(effort["avg_power_w"] / ftp * 100)
    return found
