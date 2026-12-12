"""Ride signals (D2 section 10, D3 section 6.12): reasons for the coach to suggest a test or a new value. Each is
a reason to ask, never a change by itself.

1. IF above 1.05 for a ride or part of about 60 minutes (Coggan: "often a sign" FTP is set too low).
2. Highest 5-second HR above the current max HR, chest strap only, any sport (D2: 5 s is a Choice).
3. Maximal efforts or CP from rides well above what the current FTP predicts: D2 gives no figure for "well
   above", so the facts are stored and `fires` stays None until JP sets one (open point, not invented).
"""

import numpy as np

from cyclotron.analysis._session import SessionData
from cyclotron.science import api as science

IF_SIGNAL = 1.05
IF_SIGNAL_S = 3600
NP_WINDOW_S = 30


def best_np(power: list, seconds: int) -> float | None:
    """The highest NP over any stretch of `seconds` (30 s means, 4th power, mean, 4th root)."""
    if not power or len(power) < seconds:
        return None
    means = np.array([m if m is not None else np.nan for m in science.window_means(power, NP_WINDOW_S)])
    span = seconds - NP_WINDOW_S + 1
    if len(means) < span:
        return None
    fourth = np.where(np.isnan(means), 0.0, means**4)
    count = np.where(np.isnan(means), 0, 1)
    s4 = np.concatenate(([0.0], np.cumsum(fourth)))
    sc = np.concatenate(([0], np.cumsum(count)))
    n = sc[span:] - sc[:-span]
    ok = n >= span * 0.5
    if not ok.any():
        return None
    return float((((s4[span:] - s4[:-span])[ok] / n[ok]) ** 0.25).max())


def signals(sd: SessionData, result: dict, ftp: int | None, max_hr: int | None) -> dict:
    out: dict = {"if_over": None, "hr_over_max": None, "above_ftp": None}
    cycling = result.get("cycling")
    if cycling and ftp:
        found = best_np(sd.line.get("power"), IF_SIGNAL_S)
        if found and found / ftp > IF_SIGNAL:
            out["if_over"] = {"np_w": round(found), "if": round(found / ftp, 3), "seconds": IF_SIGNAL_S}
    hr = result["hr"]
    if hr["chest_strap"] and max_hr and hr["max_hr_5s_bpm"] and hr["max_hr_5s_bpm"] > max_hr:
        out["hr_over_max"] = {"max_hr_5s_bpm": hr["max_hr_5s_bpm"], "max_hr_bpm": max_hr}
    if cycling and ftp:
        maximal = [e for e in cycling["cp_efforts"] if e["kind"] == "maximal"]
        cp = cycling.get("cp_used") or {}
        out["above_ftp"] = {"maximal_efforts": len(maximal), "cp_w": cp.get("cp"), "cp_source": cp.get("source"),
                            "cp_pct_ftp": round(cp["cp"] / ftp * 100) if cp.get("cp") else None, "fires": None}  # fmt: skip
    return out
