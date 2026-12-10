"""science: every D2 formula and v1 calculation rule as pure functions, and shared fixed lists.

No database and no files: plain data in, plain data out.
"""

from cyclotron.science._intensity import BANDS, MIXES, RANGES, SHIFT_POINTS

__all__ = ["BANDS", "MIXES", "RANGES", "SHIFT_POINTS"]
