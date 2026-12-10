"""Intensity mix: the three bands and the agreed target ranges per mix (v1 intensity.py, JP 28 Nov).

Kept in science because modules on several layers need the same fixed lists (D3 section 1.1).
"""

# In display order, top to bottom: above threshold, high aerobic, low aerobic. zone: the band's top zone, for its colour.
BANDS = (
    ("above", "Above threshold", "z5"),
    ("high", "High aerobic", "z4"),
    ("low", "Low aerobic", "z2"),
)

MIXES = ("pyramidal", "polarised", "threshold")

# Target shares (%) of 4-week band time, low / high / above threshold for each mix.
RANGES: dict[str, dict[str, tuple[int, int]]] = {
    "pyramidal": {"low": (65, 85), "high": (12, 28), "above": (3, 10)},
    "polarised": {"low": (72, 85), "high": (0, 10), "above": (10, 20)},
    "threshold": {"low": (40, 60), "high": (35, 55), "above": (0, 12)},
}

# + / -: this week's share against the 4-week share, in percentage points (JP 28 Nov).
SHIFT_POINTS = 1.5
