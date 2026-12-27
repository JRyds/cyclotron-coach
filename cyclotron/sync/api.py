"""sync: when things run (D3 sections 3 and 8). Opening the app fetches activities (at most every 15 minutes);
the morning window fetches health; the first key brings 90 days of history; the nightly backup runs here too.
Every function takes athlete_id first."""

import threading
from datetime import UTC, date, datetime, timedelta

from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.garmin import api as garmin
from cyclotron.platform import api as platform
from cyclotron.sync import _runs, _work

__all__ = [
    "health_due",
    "is_syncing",
    "on_open",
    "on_key_saved",
    "on_values_changed",
    "refresh",
    "start_background",
    "status",
]

HEALTH_WINDOW_START_HOUR = 6
HEALTH_WINDOW_END_HOUR = 10
HEALTH_INTERVAL_MIN = 15
OPEN_SYNC_MIN_GAP_MIN = 15
TICK_S = 60


def is_syncing(athlete_id: int) -> bool:
    return _runs.is_syncing(athlete_id)


def _ago(text: str | None, minutes: int) -> bool:
    return bool(text) and datetime.now(UTC) - datetime.fromisoformat(text.replace("Z", "+00:00")) < timedelta(
        minutes=minutes
    )


def health_due(athlete_id: int, now_local: datetime, opening_app: bool = False) -> bool:
    """v1 health_due in the athlete's own time zone: from 06:00, every 15 minutes, until today is complete; after
    10:00 only when the app is opened."""
    s = _runs.state(athlete_id)
    if not garmin.has_key(athlete_id) or s["health_done_date"] == now_local.date().isoformat():
        return False
    if now_local.hour < HEALTH_WINDOW_START_HOUR:
        return False
    if now_local.hour >= HEALTH_WINDOW_END_HOUR and not opening_app:
        return False
    return not _ago(s["last_health_attempt_utc"], HEALTH_INTERVAL_MIN)


def _health(athlete_id: int) -> None:
    today = _work.today_for(athlete_id)
    _runs.set_state(athlete_id, last_health_attempt_utc=platform.utc_now())
    if _work.health_pass(athlete_id, today - timedelta(days=_work.REASK_DAYS), today):
        _runs.set_state(athlete_id, health_done_date=today.isoformat())


def _guarded(athlete_id: int, work, wait: bool = False) -> bool:
    """Runs work under the athlete's lock. A fetch skips when one is already running; a recalculation (wait=True)
    waits for it, so a change saved during a sync is never dropped."""
    lock = _runs.lock(athlete_id)
    if not lock.acquire(blocking=wait):
        return False
    try:
        work()
    finally:
        lock.release()
    return True


def refresh(athlete_id: int) -> bool:
    """The athlete pressed refresh: activities now, and health if today isn't complete."""
    if not garmin.has_key(athlete_id):
        return False

    def work():
        _work.activities_pass(athlete_id)
        _runs.set_state(athlete_id, last_open_sync_utc=platform.utc_now())
        if health_due(athlete_id, datetime.now(athletes.zone(athlete_id)), opening_app=True):
            _health(athlete_id)

    return _guarded(athlete_id, work)


def on_open(athlete_id: int) -> bool:
    """Opening the app: a refresh in the background, at most every 15 minutes. True when one started."""
    if not garmin.has_key(athlete_id) or _ago(_runs.state(athlete_id)["last_open_sync_utc"], OPEN_SYNC_MIN_GAP_MIN):
        return False
    threading.Thread(target=refresh, args=(athlete_id,), daemon=True).start()
    return True


def on_key_saved(athlete_id: int) -> None:
    """The 90-day history in the background, once (runs again on later ticks until it is in)."""
    threading.Thread(target=_guarded, args=(athlete_id, lambda: _work.history(athlete_id)), daemon=True).start()


def on_values_changed(athlete_id: int, day: date) -> None:
    """FTP, max HR or set HR changed from a day: the activities from then are worked out again, then the trends
    and the profile, in the background (D4: saved from its date, rides reprocessed from then)."""

    def work():
        analysis.reprocess_from(athlete_id, day)
        _work.refresh_after(athlete_id, day)

    threading.Thread(target=_guarded, args=(athlete_id, work, True), daemon=True).start()


def status(athlete_id: int) -> dict:
    s = _runs.state(athlete_id)
    return {"syncing": is_syncing(athlete_id), "history_done": bool(s["history_done"]),
            "health_done_date": s["health_done_date"], "last_open_sync_utc": s["last_open_sync_utc"],
            "garmin": garmin.status(athlete_id, _work.today_for(athlete_id))}  # fmt: skip


def tick() -> None:
    """One pass of the background loop: version catch-up, missing history, morning health, nightly backup."""
    for athlete_id in athletes.athlete_ids():
        _guarded(athlete_id, lambda a=athlete_id: _work.catch_up_if_needed(a))
        if not garmin.has_key(athlete_id):
            continue
        if not _runs.state(athlete_id)["history_done"]:
            _guarded(athlete_id, lambda a=athlete_id: _work.history(a))
        elif health_due(athlete_id, datetime.now(athletes.zone(athlete_id))):
            _guarded(athlete_id, lambda a=athlete_id: _health(a))
    platform.backup_if_due()


def start_background(stop: threading.Event | None = None) -> threading.Thread:
    stop = stop or threading.Event()

    def loop():
        while not stop.is_set():
            try:
                tick()
            except Exception as exc:  # the loop must keep running
                platform.log(None, "background", "error", f"{type(exc).__name__}: {exc}", "sync")
            stop.wait(TICK_S)

    thread = threading.Thread(target=loop, daemon=True, name="cyclotron-background")
    thread.start()
    return thread
