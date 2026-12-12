"""The heart-rate check and what kind of ride the data shows (v1 tag_check.py; D2 section 16; annex C.11.7).

Changed by JP on 11 Dec: the check reads the ride data, not the athlete's label. A ride whose power shows it was
easy or steady (science.suggested_tag: Easy or Endurance), with at least 20 minutes of both heart rate and power
and an FTP for the day, is flagged when the share of its HR time in Z3 and above is 35 points or more over
power's share there: heart rate ran high for the power. Each share is of that line's own zone time, as v1.

The athlete answers with a note for the coach ("anything going on?"); an empty note is an answer too. Every ride
counts in the trends: there is no off day and nothing is left out because of the check.
"""

from dataclasses import dataclass

CHECKED_KINDS = ("easy", "endurance")  # science.suggested_tag's names for an easy or steady ride
KIND_NAMES = {
    "easy": "Easy",
    "endurance": "Steady",
    "tempo": "Tempo",
    "sweet_spot": "Sweet spot",
    "threshold": "Threshold",
    "vo2max": "VO2 max",
    "anaerobic": "Anaerobic",
    "mixed": "Mixed efforts",
}
MIN_SECONDS = 20 * 60  # of both heart rate and power
GAP = 0.35  # heart rate's share in Z3 and up over power's


@dataclass(frozen=True)
class Check:
    hr_share: float
    power_share: float
    drift_pct: float | None
    open: bool
    note: str | None


def kind(bundle: dict) -> str | None:
    """What the ride was by its data: science.suggested_tag (easy, endurance, tempo, sweet_spot, threshold,
    vo2max, anaerobic), "mixed" when the data shows efforts without a pattern, None without power or heart rate."""
    cycling = bundle.get("cycling") or {}
    if cycling.get("suggested_tag"):
        return cycling["suggested_tag"]
    return "mixed" if cycling.get("base") else None


def _share(zones: list) -> tuple[int, float | None]:
    total = sum(z[3] for z in zones)
    return total, (sum(z[3] for z in zones if z[0] >= 3) / total if total else None)


def result(bundle: dict, answered: bool, note: str | None) -> Check | None:
    """The flagged check, or None when the ride isn't checked or heart rate fitted the power."""
    cycling = bundle.get("cycling")
    if kind(bundle) not in CHECKED_KINDS or not cycling or not cycling.get("ftp_used_w"):
        return None
    hr_s, hr_share = _share(bundle["hr"]["hr_zones"])
    power_s, power_share = _share(cycling["power_zones"])
    if hr_s < MIN_SECONDS or power_s < MIN_SECONDS or hr_share is None or power_share is None:
        return None
    if hr_share - power_share < GAP - 1e-9:
        return None
    return Check(hr_share, power_share, cycling.get("hr_drift_pct"), not answered, note)
