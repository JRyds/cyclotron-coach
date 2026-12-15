"""The app's figures for one cycling session (v1 processing.cycling_figures, D3 section 6.2-6.9).

v2 changes (D2 Part B): NP is the app's own from recorded power with the pauses rule (B 1); best efforts at 21
durations (B 3); CP-model efforts and matches beside v1's three detectors (B 5); EF and decoupling per Power Z2
block of 20 minutes or more beside the whole ride (B 6); W' by Skiba 2012 (D3 section 6.6)."""

from cyclotron.analysis import _efforts
from cyclotron.analysis._session import SessionData
from cyclotron.science import api as science


def _round(value, digits=0):
    return None if value is None else round(value, digits) if digits else round(value)


def _summary(
    sd: SessionData, power, hr, has_power: bool, ftp_w, cp, trainer_mode, weight_kg
) -> tuple[dict, float | None, float]:
    """The ride's whole-session figures, and every other figure empty until worked out."""
    line, session = sd.line, sd.session
    np_w = science.normalized_power(power, sd.moving()) if has_power else None
    avg_p = session.get("avg_power_w") or (science.mean(power) if has_power else None)
    avg_hr = session.get("avg_heart_rate_bpm") or science.mean(hr)
    timer_s = session.get("total_timer_time_s") or len(line)
    out: dict = {
        "indoor": int(sd.indoor), "ftp_used_w": ftp_w, "trainer_mode": trainer_mode, "weight_used_kg": weight_kg,
        "cp_used": cp, "np_w": _round(np_w), "variability_index": round(np_w / avg_p, 2) if np_w and avg_p else None,
        "efficiency_factor": round(np_w / avg_hr, 2) if np_w and avg_hr else None,
        "kj": round(sum(w for w in power if w) / 1000) if has_power else None,
        "hr_drift_pct": None, "tss": None, "intensity_factor": None, "last_hour": None, "best_power": [],
        "efforts": [], "cp_efforts": [], "matches": [], "durability": [], "power_zones": [], "hr_minutes": [],
        "energy": None, "w_prime_low": None, "steady_blocks": [], "aerobic": None, "z2_blocks": [],
        "climbs": _efforts.climbs(line.series, sd.climbpro, sd.indoor), "base": None, "suggested_tag": None,
    }  # fmt: skip
    return out, np_w, timer_s


def _bests(power: list, line, kj_before: list, weight_kg, cp_w) -> tuple[list, list]:
    """Best efforts at each duration with the work done before them, and durability (D2 Part B 3, 7)."""
    above = _efforts.kj_before([max(0, (w or 0) - cp_w) for w in power]) if cp_w else None
    best_power = [
        {"duration_s": seconds, "watts": watts, "start_s": at, "start_utc": line.start_text(at),
         "kj_before": round(kj_before[at], 1),
         "kj_per_kg_before": round(kj_before[at] / weight_kg, 2) if weight_kg else None,
         "above_cp_kj_per_kg_before": round(above[at] / weight_kg, 2) if weight_kg and above else None}
        for seconds, (watts, at) in science.best_efforts_at(power).items()
    ]  # fmt: skip
    durability = [
        {"after_kj_per_kg": kj, "duration_s": seconds, "watts": watts,
         "above_cp_kj_per_kg": bests.get("above_cp_kj_per_kg")}
        for kj, bests in science.durability(power, weight_kg, cp_w).items()
        for seconds, watts in bests.items() if seconds != "above_cp_kj_per_kg"
    ]  # fmt: skip
    return best_power, durability


def figures(sd: SessionData, ftp_w: int | None, max_hr: int | None, cp: dict | None, trainer_mode: str | None,
            weight_kg: float | None) -> dict:  # fmt: skip
    line, power, hr = sd.line, sd.line.get("power"), sd.line.get("hr") or [None] * len(sd.line)
    has_power = bool(power) and any(power)
    out, np_w, timer_s = _summary(sd, power, hr, has_power, ftp_w, cp, trainer_mode, weight_kg)
    out["climbs"] = _efforts.climb_load(out["climbs"], line.series, ftp_w)
    found_if = science.intensity(np_w, timer_s, ftp_w)
    if found_if:
        out["tss"], out["intensity_factor"] = found_if
    if not has_power:
        if any(h for h in hr if h):
            out["base"] = science.base([None] * len(hr), hr, None, max_hr, [])
            out["suggested_tag"] = science.suggested_tag(out["base"], [])
        return out
    cp_w, w_prime_kj = (cp or {}).get("cp"), (cp or {}).get("w_prime_kj")
    w_prime_j = w_prime_kj * 1000 if w_prime_kj else None
    balance = science.w_prime_balance(power, cp_w, w_prime_j) if cp_w and w_prime_j else []
    kj_before = _efforts.kj_before(power)
    ctx = {"ftp": ftp_w, "cp": cp_w, "w_prime_j": w_prime_j, "balance": balance, "kj_before": kj_before,
           "climbs": out["climbs"]}  # fmt: skip
    out["hr_drift_pct"] = science.hr_drift(power, hr)
    out["best_power"], out["durability"] = _bests(power, line, kj_before, weight_kg, cp_w)
    out["hr_minutes"] = science.hr_minutes(power, hr)
    out["last_hour"] = science.last_hour(out["hr_minutes"], len(line))
    found = science.efforts(power, hr, ftp_w) if ftp_w else []
    out["base"] = science.base(power, hr, ftp_w, max_hr, found)
    out["suggested_tag"] = science.suggested_tag(out["base"], found)
    out["efforts"] = [_efforts.enrich(e, line, ctx) for e in found]
    out["cp_efforts"] = [_efforts.enrich(e, line, ctx) for e in science.cp_efforts(power, cp_w, w_prime_kj)]
    out["matches"] = [_efforts.enrich(e, line, ctx) for e in science.matches(power, ftp_w)]
    seconds = science.power_zone_seconds(power, ftp_w)
    out["power_zones"] = [(zone, *science.power_range(zone, ftp_w), secs) for zone, secs in enumerate(seconds or [])]
    out["energy"] = science.energy_split(power, ftp_w, cp)
    out["w_prime_low"] = science.w_prime_low_point(balance, w_prime_j) if balance else None
    blocks = science.steady_blocks(power, hr, ftp_w)
    out["steady_blocks"] = [_block(b, line) for b in blocks]
    out["aerobic"] = science.whole_ride(power, hr, out["variability_index"])
    out["z2_blocks"] = science.z2_blocks(power, hr, blocks)
    return out


def _block(b: dict, line: science.Timeline) -> dict:
    """A steady block with its start time, EF, decoupling and temperature (D3 analysis_steady_blocks)."""
    a, z = b["start_s"], b["start_s"] + b["duration_s"]
    power, hr, temp = (line.get(k) or [] for k in ("power", "hr", "temp"))
    return dict(b, start_utc=line.start_text(a), ef=science.ef(power[a:z], hr[a:z]),
                decoupling_pct=science.hr_drift(power[a:z], hr[a:z]), temperature_c=_round(science.mean(temp[a:z]), 1))  # fmt: skip
