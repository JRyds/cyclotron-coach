"""Cycling VO2 max (PRO-010, decision 0096; P5 design note). Domain code only.

CycloTron's own estimate; Garmin's is never used (D0039). One cycling figure, from the best 5-minute power per kg by
Sitko et al. (2021), "Five-minute power-based test to predict maximal oxygen consumption in road cycling", Int J
Sports Physiol Perform 17(1): 9-15, https://doi.org/10.1123/ijspp.2020-0923:

    VO2 max (ml/kg/min) = 16.6 + 8.87 x 5-minute power (W/kg)

Each ride's best 5 minutes and the weight it was worked out with are stored when the ride is processed and never
change (D0044), so a day's estimate never changes either. The estimate for a day is from the ride with the highest
5-minute W/kg in the 42 days up to it, the same window as the Estimated FTP tile (D0043). Worked out on reading, as
Estimated FTP is: no figure of its own is stored.
"""

from datetime import date, timedelta

INTERCEPT = 16.6
SLOPE = 8.87  # ml/kg/min per W/kg
WINDOW_DAYS = 42
DURATION_S = "300"
METHOD = "Sitko et al. 2021"


def estimate(w_per_kg: float) -> float:
    """VO2 max in ml/kg/min, to one decimal, from 5-minute power per kg."""
    return round(INTERCEPT + SLOPE * w_per_kg, 1)


def ride_w_per_kg(extras: dict) -> tuple[float, int, float] | None:
    """A ride session's 5-minute power per kg, its watts and the weight used, or None without both."""
    watts = (extras.get("best_efforts") or {}).get(DURATION_S)
    weight = extras.get("weight_used_kg")
    if not watts or not weight:
        return None
    return watts / weight, watts, weight


def series(rides: list, until: date) -> list[dict]:
    """The estimate on each ride day and on `until`: value, the 5-minute W/kg, watts and weight it came from, and
    the ride's date. `rides` are progress.Ride (day, extras)."""
    points = [(r.day, found) for r in rides if (found := ride_w_per_kg(r.extras))]
    days = sorted({day for day, _ in points} | {until}) if points else []
    out = []
    for day in days:
        window = [(found, d) for d, found in points if day - timedelta(days=WINDOW_DAYS - 1) <= d <= day]
        if not window:
            out.append({"date": day.isoformat(), "value": None, "w_per_kg": None, "watts": None, "weight_kg": None,
                        "from": None})  # fmt: skip
            continue
        (w_per_kg, watts, weight), from_day = max(window, key=lambda x: x[0][0])
        out.append({"date": day.isoformat(), "value": estimate(w_per_kg), "w_per_kg": round(w_per_kg, 2),
                    "watts": watts, "weight_kg": weight, "from": from_day.isoformat()})  # fmt: skip
    return out
