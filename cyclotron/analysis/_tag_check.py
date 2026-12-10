"""Rides checked against their label, and off days (v1 tag_check.py; D2 section 16; annex C.11.7).

A ride labelled Easy or Endurance, with at least 20 minutes of both heart rate and power and an FTP for the day,
fails when the share of its HR time in Z3 and above is 35 points or more over power's share there. Each share is
of that line's own zone time, which includes coasting, below Z1 and above max. v2 checks every ride (Part B 18).

**Choice:** the check is worked out when read, from the stored zone seconds and the current label, as v1 did with
its view, so a new label is checked at once; D3's analysis_tag_checks table is not needed for that.
An off day or an open check is left out of the aerobic figures, durability, typical rides and comparisons; it
still counts in load, the intensity mix, power records and estimated FTP (v1)."""

from dataclasses import dataclass

CHECKED_TAGS = ("easy", "endurance")
MIN_SECONDS = 20 * 60  # of both heart rate and power
GAP = 0.35  # heart rate's share in Z3 and up over power's


@dataclass(frozen=True)
class Check:
    hr_share: float
    power_share: float
    drift_pct: float | None
    failed: bool
    open: bool


def _share(zones: list) -> tuple[int, float | None]:
    total = sum(z[3] for z in zones)
    return total, (sum(z[3] for z in zones if z[0] >= 3) / total if total else None)


def result(bundle: dict, label: str | None, off_day: bool, kept_label: str | None) -> Check | None:
    cycling = bundle.get("cycling")
    if label not in CHECKED_TAGS or not cycling or not cycling.get("ftp_used_w"):
        return None
    hr_s, hr_share = _share(bundle["hr"]["hr_zones"])
    power_s, power_share = _share(cycling["power_zones"])
    if hr_s < MIN_SECONDS or power_s < MIN_SECONDS or hr_share is None or power_share is None:
        return None
    failed = hr_share - power_share >= GAP - 1e-9
    answered = off_day or kept_label == label
    return Check(hr_share, power_share, cycling.get("hr_drift_pct"), failed, failed and not answered)


def counts(check: Check | None, off_day: bool) -> bool:
    """Whether the activity counts in the aerobic figures and comparisons."""
    return not off_day and not (check and check.open)
