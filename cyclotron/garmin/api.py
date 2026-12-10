"""garmin: the Personal API key, the calls to Garmin and every download with its status.
The only importer of garmin_personal_api. Raw responses are kept whole."""

from cyclotron.garmin import _fetch, _responses
from cyclotron.garmin._fetch import (
    KEY_EXPIRY_WARNING_DAYS,
    download_pending,
    fetch_health,
    fetch_weigh_ins,
    missing_days,
    search_activities,
    set_key,
    status,
)

HEALTH_KINDS = tuple(_fetch.RANGE_KINDS)  # the morning kinds, each fetched on its own

__all__ = [
    "HEALTH_KINDS",
    "KEY_EXPIRY_WARNING_DAYS",
    "check_key",
    "download_pending",
    "fetch_health",
    "fetch_weigh_ins",
    "has_key",
    "missing_days",
    "search_activities",
    "set_key",
    "sport_from_type",
    "status",
]


def has_key(athlete_id: int) -> bool:
    return _fetch._key(athlete_id) is not None


def check_key(athlete_id: int) -> str | None:
    """Try the key with one small call. None when it works, else the error as one line."""
    try:
        _fetch.run(athlete_id, lambda c: c.get_user_profile_settings())
    except Exception as exc:  # the reason goes to the athlete, nothing is raised
        return str(exc) if isinstance(exc, LookupError) else _fetch._client.describe_error(exc)
    return None


def sport_from_type(summary: dict) -> str | None:
    """Garmin's activity type key from a stored activity summary."""
    return _responses.activity_type(summary)
