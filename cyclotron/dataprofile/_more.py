"""Parts 5-9 of the data profile (v1 data_profile.py; D2 section 13): capacity, load, recovery norms, technique
and Cycling VO2 max. Measured readings only: no Garmin scores or estimates."""

from datetime import date, timedelta
from statistics import median
from types import SimpleNamespace

from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.health import api as health
from cyclotron.science import api as science

NORM_DAYS = 60
LOAD_WEEKS = 6
TECHNIQUE_READY_RIDES = 5


def _entry(entry: dict | None) -> dict | None:
    if not entry:
        return None
    return {k: entry.get(k) for k in ("value", "valid_from", "method", "source")}


def capacity(athlete_id: int, rides: list[dict], today: date) -> dict:
    values = athletes.values_on(athlete_id, today)
    points = [SimpleNamespace(day=r["day"], extras={"best_efforts": {"300": r["best"][300]["watts"]},
                                                    "weight_used_kg": r["cycling"].get("weight_used_kg")})
              for r in rides if r["sport"] == "cycling" and r["best"].get(300)]  # fmt: skip
    estimate = science.vo2max_series(points, today)
    latest = estimate[-1] if estimate and estimate[-1]["value"] else None
    rides_cp = analysis.cp_from_rides(athlete_id, today + timedelta(days=1))
    return {
        "ftp": _entry(values.get("ftp")), "cp": _entry(values.get("cp")), "w_prime_kj": _entry(values.get("w_prime")),
        "p5_baseline": _entry(values.get("p5_baseline")),
        "cp_from_rides": rides_cp,  # shown as "CP from rides", never replaces a tested CP (D2 section 7)
        "vo2max": {"ml_kg_min": latest["value"], "from_ride": latest["from"], "w_per_kg_5min": latest["w_per_kg"],
                   "method": "Sitko et al. 2021"} if latest else None,
        "vo2max_note": "Cycling VO2 max, the app's estimate from the best 5 minutes in the last 6 weeks" if latest
        else "no ride with 5-minute power and a weight in the last 6 weeks",
    }  # fmt: skip


def load(rides: list[dict], today: date, trend_day: dict | None) -> dict:
    monday = today - timedelta(days=today.weekday())
    weeks = []
    for back in range(LOAD_WEEKS - 1, -1, -1):
        start = monday - timedelta(weeks=back)
        by_type: dict[str, dict] = {}
        for r in rides:
            if start <= r["day"] <= start + timedelta(days=6):
                kind = "ride" if r["sport"] == "cycling" else (r["sport"] or "other")
                item = by_type.setdefault(kind, {"hours": 0.0, "load": 0.0, "count": 0})
                item["hours"] += r["duration_s"] / 3600
                item["load"] += r["load"] or 0
                item["count"] += 1
        weeks.append({
            "week_of": start.isoformat(),
            "by_type": {k: {"hours": round(v["hours"], 1), "load": round(v["load"]), "count": v["count"]}
                        for k, v in by_type.items()},
            "hours": round(sum(v["hours"] for v in by_type.values()), 1),
            "load": round(sum(v["load"] for v in by_type.values())),
        })  # fmt: skip
    t = trend_day or {}
    return {
        "weeks": weeks,
        **{k: t.get(k) for k in ("load_7d", "usual_load", "fitness", "fatigue", "form", "settling")},
    }


def recovery(athlete_id: int, today: date) -> dict:
    """Usual range (20th to 80th percentile) and median of resting HR, HRV and sleep hours over 60 days."""
    days = health.days(athlete_id, today - timedelta(days=NORM_DAYS - 1), today)
    out: dict = {}
    for key, column, scale in (
        ("rhr", "resting_hr", 1),
        ("hrv", "hrv_overnight_ms", 1),
        ("sleep_hours", "sleep_s", 3600),
    ):
        points = [(d["date"], d[column] / scale) for d in days if d.get(column) is not None]
        if not points:
            out[key] = None
            continue
        values = [v for _, v in points]
        out[key] = {"usual_low": round(science.percentile(values, 0.2), 1),
                    "usual_high": round(science.percentile(values, 0.8), 1), "median": round(median(values), 1),
                    "days": len(values), "latest": round(values[-1], 1), "latest_date": points[-1][0]}  # fmt: skip
    return out


def _spread(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"median": round(median(values), 1), "low": min(values), "high": max(values), "rides": len(values)}


def technique(rides: list[dict], lr_balance) -> dict:
    """Pedalling figures from rides with Rally (or Vector) pedals: Garmin's measured session fields."""
    rally = [r for r in rides if r["sport"] == "cycling" and (r["session"].get("left_right_balance") is not None
             or r["session"].get("avg_left_pco_mm") is not None)]  # fmt: skip
    return {
        "rides": len(rally), "ready_to_compare": len(rally) >= TECHNIQUE_READY_RIDES,
        "cadence": _spread([r["session"].get("avg_cadence") for r in rally]),
        "left_balance": _spread([(lr_balance(r["session"].get("left_right_balance")) or {}).get("left") for r in rally]),
        "left_pco_mm": _spread([r["session"].get("avg_left_pco_mm") for r in rally]),
        "right_pco_mm": _spread([r["session"].get("avg_right_pco_mm") for r in rally]),
        "standing_pct": _spread([round(r["session"]["time_standing_s"] / r["duration_s"] * 100, 1) for r in rally
                                 if r["session"].get("time_standing_s") and r["duration_s"]]),
    }  # fmt: skip
