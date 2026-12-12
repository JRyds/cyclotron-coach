"""The connection to Garmin's Personal API with Garmin's own library (v1 garmin.py and sync.with_client).

Each athlete's bearer token is cached in tokens/ and renewed by the library when under an hour is left.
A per-athlete lock guards the token file (v1). One 401 retries once with a fresh token (v1).
"""

import threading
from collections.abc import Callable
from typing import Any

from garmin_personal_api import GarminPersonalApiClient, HttpError, PersonalApiAuthenticator

from cyclotron.platform import api as platform

_token_locks: dict[int, threading.Lock] = {}
_locks_guard = threading.Lock()


def _token_lock(athlete_id: int) -> threading.Lock:
    with _locks_guard:
        return _token_locks.setdefault(athlete_id, threading.Lock())


def open_client(athlete_id: int, api_key: str, force_refresh: bool = False) -> GarminPersonalApiClient:
    cache = platform.data_path() / "tokens" / f"athlete_{athlete_id}.json"
    cache.parent.mkdir(parents=True, exist_ok=True)
    with _token_lock(athlete_id), PersonalApiAuthenticator(bearer_token_cache_file=cache) as auth:
        token = auth.obtain_token(api_key, force_refresh=force_refresh)
    return GarminPersonalApiClient(token.access_token)


# Tests replace this with a fake client.
client_factory: Callable[..., Any] = open_client


def describe_error(exc: Exception) -> str:
    if isinstance(exc, HttpError):
        return f"Garmin returned HTTP {exc.status_code}: {exc.response_text[:300]}"
    return f"{type(exc).__name__}: {exc}"


def with_client(athlete_id: int, api_key: str, work: Callable[[Any], Any]) -> Any:
    """Run work(client). If Garmin rejects the token (401), get a fresh one and try once more."""
    for force_refresh in (False, True):
        client = client_factory(athlete_id, api_key, force_refresh)
        try:
            return work(client)
        except HttpError as exc:
            if exc.status_code == 401 and not force_refresh:
                continue
            raise
        finally:
            client.close()
    return None


def is_unauthorised(exc: Exception) -> bool:
    return isinstance(exc, HttpError) and exc.status_code == 401
