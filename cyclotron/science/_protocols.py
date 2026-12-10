"""FTP test results by protocol (D2 section 10) and the FTP rating by W/kg (D2 section 18).

The athlete keeps one FTP method. CP tests give CP and W', not FTP (see _cp.py).
"""

TWENTY_MIN_FACTOR = 0.95  # Coggan and Allen
EIGHT_MIN_FACTOR = 0.90  # CTS: 90% of the higher of two 8-minute efforts
RAMP_FACTOR = 0.75  # TrainerRoad: 75% of the best 1-minute power

# Allen and Coggan 2010, as Garmin prints it: (floor W/kg, band), highest first.
FTP_RATING = {
    "male": ((5.05, "Superior"), (3.93, "Excellent"), (2.79, "Good"), (2.23, "Fair"), (0.0, "Untrained")),
    "female": ((4.30, "Superior"), (3.33, "Excellent"), (2.36, "Good"), (1.90, "Fair"), (0.0, "Untrained")),
}


def from_20min(avg_w: float) -> int:
    return round(avg_w * TWENTY_MIN_FACTOR)


def from_8min(first_w: float, second_w: float) -> int:
    return round(max(first_w, second_w) * EIGHT_MIN_FACTOR)


def from_ramp(best_1min_w: float) -> int:
    return round(best_1min_w * RAMP_FACTOR)


def from_progression(avg_w: float) -> int:
    """Empirical Cycling's progression test: the average of the whole test."""
    return round(avg_w)


def ftp_rating(ftp: int | None, weight_kg: float | None, sex: str | None) -> dict | None:
    if not ftp or not weight_kg or sex not in FTP_RATING:
        return None
    w_per_kg = ftp / weight_kg
    band = next(name for floor, name in FTP_RATING[sex] if round(w_per_kg, 2) >= floor)
    return {"w_per_kg": round(w_per_kg, 2), "band": band}
