"""analysis: each activity worked out once with the values and settings in force that day, and its bundle stored
(D3 section 6). Every function takes athlete_id first."""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.analysis import _hr_check, _process, _store
from cyclotron.analysis._hr_check import KIND_NAMES
from cyclotron.analysis._process import PROCESSING_VERSION
from cyclotron.analysis._store import best_efforts, cp_from_rides, hr_minutes
from cyclotron.platform import api as platform

__all__ = ["KIND_NAMES", "PROCESSING_VERSION", "best_efforts", "bundle", "catch_up", "cp_from_rides", "fill_waiting", "hr_minutes", "process",
           "reprocess_from", "hr_check", "kind"]  # fmt: skip


def process(athlete_id: int, activity_id: int) -> bool:
    """Work out one activity. False if it couldn't be done: the error is stored and logged, and one bad file
    never stops the rest (v1)."""
    try:
        _process.process(athlete_id, activity_id)
        return True
    except Exception as exc:  # noqa: BLE001 - any failure is kept on the activity
        item = activities.get(athlete_id, activity_id) or {}
        error = f"{type(exc).__name__}: {exc}"
        _store.save_error(athlete_id, activity_id, item.get("local_date", ""), PROCESSING_VERSION, error)
        platform.log(athlete_id, "processing", "warning", f"Activity {activity_id}: figures not worked out. {error}",
                     "analysis")  # fmt: skip
        return False


def bundle(athlete_id: int, activity_id: int) -> list[dict]:
    """The stored bundles of an activity, one per session, with the values and settings they used."""
    return _store.bundles(athlete_id, activity_id)


def reprocess_from(athlete_id: int, day: date | None) -> int:
    """Work out again every activity from a day on (a dated value or setting changed), and any on an older
    processing version. Returns how many were worked out."""
    ids = {a["id"] for a in activities.list(athlete_id, start=day.isoformat() if day else None, hidden=True)}
    ids |= set(_store.activity_ids_from(athlete_id, None, PROCESSING_VERSION))
    items = sorted((activities.get(athlete_id, i) for i in ids), key=lambda a: a["start_utc"])
    return sum(process(athlete_id, a["id"]) for a in items)


def catch_up(athlete_id: int) -> date | None:
    """Work out again only the activities stored on an older PROCESSING_VERSION. Returns the earliest day redone."""
    ids = _store.activity_ids_from(athlete_id, None, PROCESSING_VERSION)
    items = sorted((a for i in ids if (a := activities.get(athlete_id, i))), key=lambda a: a["start_utc"])
    if not items:
        return None
    done = sum(process(athlete_id, a["id"]) for a in items)
    msg = (
        f"Reprocessed {done} activities to processing version {PROCESSING_VERSION}"
        if done == len(items)
        else f"Reprocessed {done} of {len(items)} activities to processing version {PROCESSING_VERSION}"
    )
    platform.log(athlete_id, "processing", "ok", msg, "analysis")
    return date.fromisoformat(items[0]["local_date"])


def hr_check(athlete_id: int, activity_id: int):
    """The ride's heart-rate check (open until the athlete answers), or None when it isn't flagged."""
    found = _store.bundles(athlete_id, activity_id)
    given = activities.get_input(athlete_id, activity_id)
    return _hr_check.result(found[0], bool(given.get("check_answered")), given.get("check_note")) if found else None


def kind(athlete_id: int, activity_id: int) -> str | None:
    """What kind of ride the data shows (easy, endurance, tempo, ..., mixed), or None."""
    found = _store.bundles(athlete_id, activity_id)
    return _hr_check.kind(found[0]) if found else None


def fill_waiting(athlete_id: int) -> date | None:
    """Work out again the activities with a figure waiting (TRIMP for its resting HR) once readings arrive.
    Returns the earliest day whose figures changed, or None."""
    filled = None
    for activity_id, local_date in _store.waiting_ids(athlete_id):
        before = _store.bundles(athlete_id, activity_id)
        process(athlete_id, activity_id)
        if _store.bundles(athlete_id, activity_id) != before:
            day = date.fromisoformat(local_date)
            filled = min(filled, day) if filled else day
    return filled
