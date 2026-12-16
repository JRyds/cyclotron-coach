"""Target validation: power/HR zones and % ranges, cadence, speed, and no-target (v1 workouts.py)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

from cyclotron.calendar._limits import (
    CADENCE_RANGE,
    HR_PCT_RANGE,
    HR_ZONES,
    POWER_PCT_RANGE,
    POWER_ZONES,
    TARGET_KINDS,
)


def _range(low, high, floor, top, what: str) -> None:
    """Refuse a missing, out-of-bounds or upside-down range."""
    if low is None or high is None:
        raise ValueError(f"Enter both ends of the range, in {what}.")
    if not (floor <= low <= top and floor <= high <= top):
        raise ValueError(f"Keep the range between {floor} and {top} {what}.")
    if low > high:
        raise ValueError("The low end must not be above the high end.")


class Target(BaseModel):
    """A step's target: open, a power or heart rate zone or range, a cadence range or a speed range."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["open", "power_zone", "power_pct_ftp", "hr_zone", "hr_pct_max", "cadence", "speed"] = "open"
    zone: int | None = None
    low_pct: int | None = None
    high_pct: int | None = None
    low_rpm: int | None = None
    high_rpm: int | None = None
    low_kmh: float | None = None
    high_kmh: float | None = None

    @model_validator(mode="after")
    def _fits_kind(self) -> "Target":
        used = {
            "zone": self.zone is not None,
            "pct": self.low_pct is not None or self.high_pct is not None,
            "rpm": self.low_rpm is not None or self.high_rpm is not None,
            "kmh": self.low_kmh is not None or self.high_kmh is not None,
        }
        wanted = {
            "power_zone": "zone",
            "hr_zone": "zone",
            "power_pct_ftp": "pct",
            "hr_pct_max": "pct",
            "cadence": "rpm",
            "speed": "kmh",
        }.get(self.kind)
        if any(v for k, v in used.items() if k != wanted):
            raise ValueError(f"{TARGET_KINDS[self.kind]} takes only its own values.")
        if self.kind in ("power_zone", "hr_zone"):
            top = POWER_ZONES if self.kind == "power_zone" else HR_ZONES
            if self.zone is None or not 1 <= self.zone <= top:
                raise ValueError(f"Choose a zone from 1 to {top}.")
        elif self.kind in ("power_pct_ftp", "hr_pct_max"):
            low, high = POWER_PCT_RANGE if self.kind == "power_pct_ftp" else HR_PCT_RANGE
            what = "% of FTP" if self.kind == "power_pct_ftp" else "% of max heart rate"
            _range(self.low_pct, self.high_pct, low, high, what)
        elif self.kind == "cadence":
            _range(self.low_rpm, self.high_rpm, *CADENCE_RANGE, "rpm")
        elif self.kind == "speed":
            if self.low_kmh is None or self.high_kmh is None:
                raise ValueError("Enter both ends of the range, in km/h.")
            if self.low_kmh <= 0 or self.high_kmh <= 0:
                raise ValueError("Speeds must be above 0 km/h.")
            if self.low_kmh > self.high_kmh:
                raise ValueError("The low end must not be above the high end.")
        return self

    @property
    def is_range(self) -> bool:
        """Whether the target is set rather than open."""
        return self.kind != "open"

    @property
    def is_power(self) -> bool:
        """Whether the target is power."""
        return self.kind in ("power_zone", "power_pct_ftp")

    @property
    def is_hr(self) -> bool:
        """Whether the target is heart rate."""
        return self.kind in ("hr_zone", "hr_pct_max")
