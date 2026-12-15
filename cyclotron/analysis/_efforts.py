"""What each effort carries (D2 section 5, D3 section 6.7-6.8): time and distance into the ride, power, NP, % of
FTP and CP, HR, cadence, gradient, metres climbed, the climb it is on, W' spent and kJ done before it. Climbs come
from ClimbPro when the file has it, else the app's own by D2's climb rule."""

from cyclotron.science import api as science

NP_MIN_S = 30  # NP only for a stretch of 30 s or more (D2 section 2, v1)


def _values(series: list | None, a: int, b: int) -> list:
    return [v for v in (series or [])[a:b] if v is not None]


def _first(series: list | None, a: int, b: int):
    return next((v for v in (series or [])[a:b] if v is not None), None)


def _last(series: list | None, a: int, b: int):
    return next((v for v in reversed((series or [])[a:b]) if v is not None), None)


def climb_figures(series: dict, a: int, b: int) -> dict:
    """Length, gain and average gradient of a stretch from distance and altitude."""
    d0, d1 = _first(series.get("distance"), a, b + 1), _last(series.get("distance"), a, b + 1)
    h0, h1 = _first(series.get("altitude"), a, b + 1), _last(series.get("altitude"), a, b + 1)
    if None in (d0, d1, h0, h1) or d1 - d0 <= 0:
        return {"length_m": None, "gain_m": None, "grade_pct": None}
    return {"length_m": round(d1 - d0), "gain_m": round(h1 - h0), "grade_pct": round((h1 - h0) / (d1 - d0) * 100, 1)}


def climbs(series: dict, climbpro: list[tuple[int, int]], indoor: bool) -> list[dict]:
    if indoor:
        return []
    if climbpro:
        return [{"start_s": a, "end_s": b, "source": "ClimbPro", **climb_figures(series, a, b)} for a, b in climbpro]
    if not series.get("distance") or not series.get("altitude"):
        return []
    return [dict(c, source="CycloTron") for c in science.find_climbs(series["distance"], series["altitude"])]


def climb_load(climbs: list[dict], series: dict, ftp: int | None) -> list[dict]:
    """Each climb with its average power, % of the FTP used that day and average heart rate over its span, from the
    1-second streams. Each is None where nothing was recorded on the climb (D2 section 5 climb figures)."""
    out = []
    for c in climbs:
        a, b = c["start_s"], c["end_s"]
        watts, hr = _values(series.get("power"), a, b), _values(series.get("hr"), a, b)
        avg = sum(watts) / len(watts) if watts else None
        out.append({**c, "avg_power_w": round(avg) if avg is not None else None,
                    "pct_ftp": round(avg / ftp * 100) if avg is not None and ftp else None,
                    "avg_hr_bpm": round(sum(hr) / len(hr)) if hr else None})  # fmt: skip
    return out


def _climbed(altitude: list | None, a: int, b: int) -> float | None:
    values = _values(altitude, a, b)
    if len(values) < 2:
        return None
    return round(sum(max(0.0, y - x) for x, y in zip(values, values[1:], strict=False)), 1)


def enrich(effort: dict, line: science.Timeline, ctx: dict) -> dict:
    """ctx: ftp, cp, w_prime_j, balance, kj_before (cumulative kJ per second), climbs."""
    a, t = effort["start_s"], effort["duration_s"]
    b = a + t
    s = line.series
    power = (s.get("power") or [])[a:b]
    watts = [w for w in power if w is not None]
    avg = sum(watts) / len(watts) if watts else None
    np_w = science.normalized_power(power) if t >= NP_MIN_S else None
    hr, cad = _values(s.get("hr"), a, b), _values(s.get("cadence"), a, b)
    dist0 = _first(s.get("distance"), a, b)
    on = next((n for n, c in enumerate(ctx["climbs"], 1) if c["start_s"] <= a < c["end_s"]), None)
    out = {
        **effort,
        "start_utc": line.start_text(a) if a < len(line) else None,
        "distance_km": round(dist0 / 1000, 2) if dist0 is not None else None,
        "avg_power_w": round(avg) if avg is not None else None,
        "np_w": round(np_w) if np_w else None,
        "pct_ftp": round(avg / ctx["ftp"] * 100) if avg is not None and ctx["ftp"] else None,
        "pct_cp": round(avg / ctx["cp"] * 100) if avg is not None and ctx["cp"] else None,
        "avg_hr_bpm": round(sum(hr) / len(hr)) if hr else None,
        "avg_cadence_rpm": round(sum(cad) / len(cad)) if cad else None,
        "grade_pct": climb_figures(s, a, b - 1)["grade_pct"],
        "climbed_m": _climbed(s.get("altitude"), a, b),
        "on_climb": on,
        "w_prime_used_kj": science.w_prime_used_in(ctx["balance"], ctx["w_prime_j"], a, b) if ctx["balance"] else None,
        "kj_before": round(ctx["kj_before"][a], 1) if ctx["kj_before"] else None,
    }
    return out


def kj_before(power: list | None) -> list[float]:
    """Work done before each second, in kJ (no-data seconds add none)."""
    out, total = [], 0.0
    for w in power or []:
        out.append(total)
        total += (w or 0) / 1000
    return out
