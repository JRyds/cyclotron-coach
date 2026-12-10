"""Reading Garmin's responses (v1 sync.py helpers, kept as they were)."""

import io
import zipfile
from datetime import UTC, datetime
from typing import Any

from cyclotron.platform import api as platform


def as_list(value: Any) -> list:
    """Garmin sometimes returns a list, sometimes an object holding a list."""
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for key in ("activities", "activityList", "data", "items", "results"):
            if isinstance(value.get(key), list):
                return value[key]
        for item in value.values():
            if isinstance(item, list):
                return item
    return []


def split_by_date(value: Any) -> dict[str, list]:
    """Group the items of a range response by their calendar date."""
    out: dict[str, list] = {}
    for item in as_list(value):
        if not isinstance(item, dict):
            continue
        day = item.get("calendarDate") or item.get("date")
        if isinstance(day, str) and len(day) >= 10:
            out.setdefault(day[:10], []).append(item)
    return out


SLEEP_KEYS = ("sleepTimeSeconds", "deepSleepSeconds", "sleepStartTimestampGMT", "sleepStartTimestampLocal")


def sleep_found(value: Any) -> bool:
    """True if a sleep response actually contains a night's sleep (a sleep figure is non-zero, annex E.27)."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key in SLEEP_KEYS and item not in (None, 0, "", False):
                return True
            if sleep_found(item):
                return True
    elif isinstance(value, list):
        return any(sleep_found(item) for item in value)
    return False


def found(kind: str, value: Any) -> bool:
    """Whether a day's response holds data (sleep by v1's rule; others when not empty)."""
    if kind == "sleep":
        return sleep_found(value)
    return bool(as_list(value)) if isinstance(value, list) else bool(value)


def activity_type(item: dict) -> str | None:
    value = item.get("activityType")
    if isinstance(value, dict):
        return value.get("typeKey")
    return value if isinstance(value, str) else None


def garmin_time(value) -> str | None:
    """Garmin's '2026-11-23 10:58:44' (UTC) as stored UTC text."""
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return platform.utc_text(moment if moment.tzinfo else moment.replace(tzinfo=UTC))


def extract_fit(content: bytes) -> tuple[bytes, str]:
    """(file bytes, extension). Garmin sends a zip that usually holds one .fit file."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            for name in archive.namelist():
                if name.lower().endswith(".fit"):
                    return archive.read(name), "fit"
    except zipfile.BadZipFile:
        if content[8:12] == b".FIT":
            return content, "fit"
    return content, "zip"
