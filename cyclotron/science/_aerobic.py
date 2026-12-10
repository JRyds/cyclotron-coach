"""Aerobic efficiency (D2 section 6): EF and decoupling for the whole ride (v1) and for each Power Z2
steady block of 20 minutes or more.

EF = NP / average HR (TrainingPeaks). Decoupling = (EF first half - EF second half) / EF first half x 100,
needing 20 minutes. A ride with VI above 1.1 is marked not steady (v1 activity_store.STEADY_VI).
"""

from cyclotron.science._metrics import hr_drift, normalized_power
from cyclotron.science._timeline import mean

STEADY_VI = 1.1
BLOCK_MIN_S = 1200  # 20 minutes (TrainingPeaks)


def ef(power: list, hr: list) -> float | None:
    np_w, avg_hr = normalized_power(power), mean(hr)
    if not np_w or not avg_hr:
        return None
    return round(np_w / avg_hr, 2)


def whole_ride(power: list, hr: list, vi: float | None) -> dict:
    return {
        "ef": ef(power, hr),
        "decoupling_pct": hr_drift(power, hr),
        "steady_ride": vi is not None and vi <= STEADY_VI,
    }


def z2_blocks(power: list, hr: list, blocks: list[dict]) -> list[dict]:
    """EF and decoupling for each Z2 steady block of 20 minutes or more (blocks from steady_blocks.find)."""
    out = []
    for block in blocks:
        if block["level"] != "z2" or block["duration_s"] < BLOCK_MIN_S:
            continue
        a, b = block["start_s"], block["start_s"] + block["duration_s"]
        out.append(
            {
                "start_s": a,
                "duration_s": block["duration_s"],
                "ef": ef(power[a:b], hr[a:b]),
                "decoupling_pct": hr_drift(power[a:b], hr[a:b]),
                "avg_power_w": block.get("avg_power_w"),
                "avg_hr_bpm": block.get("avg_hr_bpm"),
            }
        )
    return out
