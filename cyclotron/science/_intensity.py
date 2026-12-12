"""Intensity mix: the three bands, the agreed target ranges per mix, and this week's shift against 4 weeks.

Agreed with JP 28 Nov (docs/archive/COACH_DESIGN.md, "Home screen piece"). Domain code only. Used by the Home card, its
detail page and flag rule 6 (app/flags.py), so the card and the flag always read the same ranges.

Bands are time in zone as the app counts it (session_bands): power zones Z1-2, Z3-4, Z5+ for rides with power and
FTP, otherwise HR zones. Shares are of the window's total band time.
"""

from dataclasses import dataclass

# In display order, top to bottom as JP reads them: above threshold, high aerobic, low aerobic.
# zone: the band's top zone, for its colour.
BANDS = (
    ("above", "Above threshold", "z5"),
    ("high", "High aerobic", "z4"),
    ("low", "Low aerobic", "z2"),
)

MIXES = ("pyramidal", "polarised", "threshold")

# Target shares (%) of 4-week band time, low / high / above threshold for each mix. Sources in docs/archive/COACH_DESIGN.md.
RANGES: dict[str, dict[str, tuple[int, int]]] = {
    "pyramidal": {"low": (65, 85), "high": (12, 28), "above": (3, 10)},
    "polarised": {"low": (72, 85), "high": (0, 10), "above": (10, 20)},
    "threshold": {"low": (40, 60), "high": (35, 55), "above": (0, 12)},
}

# + / −: this week's share against the 4-week share, in percentage points. Low enough that one session above
# threshold in an ordinary week shows a + (JP 28 Nov); small moves show nothing.
SHIFT_POINTS = 1.5


@dataclass(frozen=True)
class Band:
    """One intensity band with its share and the athlete's target range."""

    key: str
    name: str
    zone: str
    seconds: float  # 4 weeks
    share: float | None  # % of 4-week band time
    target: tuple[int, int] | None  # the chosen mix's range, None without a mix
    shift: str | None  # "up", "down" or None (no change worth showing, or nothing this week)

    @property
    def in_range(self) -> bool | None:
        """Whether the share sits in the target range, or None without both."""
        if self.target is None or self.share is None:
            return None
        return self.target[0] <= self.share <= self.target[1]


def shares(seconds: dict[str, float]) -> dict[str, float] | None:
    """Each band's share of the time, or None when there is no time."""
    total = sum(seconds.values())
    if not total:
        return None
    return {k: v / total * 100 for k, v in seconds.items()}


def shift(week: float | None, weeks4: float | None) -> str | None:
    """Up or down when a band's week share moved enough from its 4-week share, else None."""
    if week is None or weeks4 is None:
        return None
    if week - weeks4 >= SHIFT_POINTS:
        return "up"
    if weeks4 - week >= SHIFT_POINTS:
        return "down"
    return None


def bands(day: dict, mix: str | None) -> list[Band]:
    """The three bands for one athlete_days row, in display order."""
    four = {k: day[f"{k}_4w_s"] for k, _, _ in BANDS}
    week = {k: day[f"{k}_7d_s"] for k, _, _ in BANDS}
    s4, s7 = shares(four), shares(week)
    ranges = RANGES.get(mix) if mix else None
    return [
        Band(
            key,
            name,
            zone,
            four[key],
            s4[key] if s4 else None,
            ranges[key] if ranges else None,
            shift(s7[key] if s7 else None, s4[key] if s4 else None),
        )
        for key, name, zone in BANDS
    ]


def headline(found: list[Band]) -> str | None:
    """CycloTron's one line for the card: the band furthest outside its range, or in range."""
    worst, gap, short = None, 0.0, False
    for b in found:
        if b.target is None or b.share is None:
            return None
        low, high = b.target
        if low - b.share > gap:
            worst, gap, short = b, low - b.share, True
        elif b.share - high > gap:
            worst, gap, short = b, b.share - high, False
    if worst is None:
        return "Within your target mix"
    return f"{'Short of' if short else 'More than your target of'} {worst.name.lower()}"
