"""Each section's figures (v1 sections.py, split out to keep files small)."""

from cyclotron.science import _metrics as metrics
from cyclotron.science import _zones as zones

ENDS_S = 10  # heart rate at a section's start and end: the mean of its first and last 10 seconds
PEAK_S = 5


def _values(series: dict[str, list], key: str, a: int, b: int) -> list:
    return (series.get(key) or [])[a:b]


def _avg(values: list, skip_zero: bool = False) -> float | None:
    kept = [v for v in values if v is not None and (v or not skip_zero)]
    return sum(kept) / len(kept) if kept else None


def _distance(series: dict[str, list], a: int, b: int) -> tuple[float | None, float | None]:
    """Distance at the start (metres) and the length covered, from the first and last values with data."""
    values = [(i, v) for i, v in enumerate(_values(series, "distance", a, b)) if v is not None]
    if not values:
        return None, None
    return values[0][1], values[-1][1] - values[0][1]


def _elevation(series: dict[str, list], a: int, b: int) -> float | None:
    values = [v for v in _values(series, "altitude", a, b) if v is not None]
    return values[-1] - values[0] if len(values) > 1 else None


def figures(
    inputs: "Inputs",  # noqa: F821 - _sections.Inputs
    a: int,
    b: int,
) -> dict:
    """One stretch's figures. Power figures only on cycling; pace on runs and hikes."""
    s = inputs.series
    out: dict = {"start_s": a, "end_s": b, "time_s": b - a}
    start_m, length_m = _distance(s, a, b)
    out["start_m"], out["length_m"] = start_m, length_m
    change = _elevation(s, a, b)
    out["elevation_m"] = change
    out["grade_pct"] = change * 100 / length_m if change is not None and length_m else None
    if length_m and b > a:
        out["speed_kph"] = length_m / (b - a) * 3.6
    hr = _values(s, "hr", a, b)
    out["avg_hr"] = _avg(hr)
    out["hr_start"] = _avg(hr[:ENDS_S])
    out["hr_end"] = _avg(hr[-ENDS_S:])
    out["hr_zone_end"] = (
        zones.hr_zone(out["hr_end"], inputs.max_hr) if out["hr_end"] is not None and inputs.max_hr else None
    )
    out["cadence"] = _avg(_values(s, "cadence", a, b), skip_zero=True)
    out["temp_c"] = _avg(_values(s, "temp", a, b))
    if inputs.sport == "cycling" and s.get("power"):
        power = _values(s, "power", a, b)
        avg = _avg(power)
        out["avg_power"] = avg
        if b - a >= 300:  # NP is read over 5 minutes or more (it rests on 30-second rolling power)
            out["np"] = metrics.normalized_power(power)
        peak = metrics.best_mean(power, PEAK_S)
        out["peak_5s"] = peak[0] if peak else None
        out["wkg"] = avg / inputs.weight_kg if avg is not None and inputs.weight_kg else None
        out["power_zone"] = zones.power_zone(avg, inputs.ftp) if avg is not None and inputs.ftp else None
        if b - a >= 1200 and hr:
            out["drift_pct"] = metrics.hr_drift(power, hr)
    return out
