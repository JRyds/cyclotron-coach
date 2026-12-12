"""fit: decoding a FIT file into plain data with Garmin's FIT SDK (annex C.1, E.2). No tables.

Messages keep v1's column names (`power_w`, `avg_heart_rate_bpm`, `start_time_utc`), enum codes stay
numbers. 2.3 adds write_workout().
"""

from pathlib import Path

from cyclotron.fit._names import type_name
from cyclotron.fit._parts import ParsedActivity, Session, parts
from cyclotron.fit._read import read as _read, sdk_version

READER_VERSION = 1  # raise when what read() gives changes, so stored activities are read again

__all__ = ["READER_VERSION", "ParsedActivity", "Session", "read", "sdk_version", "type_name"]


def read(path: str | Path) -> ParsedActivity:
    return parts(_read(path))
