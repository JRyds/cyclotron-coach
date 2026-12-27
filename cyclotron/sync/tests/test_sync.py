"""sync orchestration with Garmin's side replaced (the garmin module's own tests cover the calls): new activities
are stored, processed and refreshed; health kinds each on their own; the morning window; history once."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.garmin import api as garmin
from cyclotron.health import api as health
from cyclotron.platform import api as platform
from cyclotron.sync import _runs, _work, api
from cyclotron.trends import api as trends
from tests import fit_samples

TZ = ZoneInfo("Europe/Madrid")
TODAY = date(2026, 1, 6)


@pytest.fixture
def fake(monkeypatch):
    athletes.save_profile(1, name="Test", time_zone="Europe/Madrid", sex="male")
    athletes.add_value(1, "max_hr", 186, "onboarding", date(2026, 1, 1))
    path = platform.data_path() / "fit/1/9.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    calls = []
    pending = [{"garmin_activity_id": "9", "fit_path": "fit/1/9.fit", "summary": {}}]
    monkeypatch.setattr(garmin, "has_key", lambda a: True)
    monkeypatch.setattr(garmin, "search_activities", lambda a, t, days=7: calls.append(("search", days)) or 1)
    monkeypatch.setattr(garmin, "download_pending", lambda a: [pending.pop()] if pending else [])
    have: dict = {}
    monkeypatch.setattr(garmin, "missing_days", lambda a, k, s, e: [] if (k, e) in have else [e])

    def fetch(a, kinds, s, e):
        calls.append(("health", kinds, s, e))
        have[(kinds[0], e)] = True
        return {e.isoformat(): {"summary": {"restingHeartRate": 50}}} if kinds == ("summary",) else {}

    monkeypatch.setattr(garmin, "fetch_health", fetch)
    monkeypatch.setattr(garmin, "fetch_weigh_ins", lambda a, s, e: [])
    monkeypatch.setattr(garmin, "status", lambda a, t: {})
    monkeypatch.setattr(_work, "today_for", lambda a: TODAY)
    return calls


def test_new_activities_are_stored_processed_and_refreshed(fake):
    assert _work.activities_pass(1) == 1
    (item,) = activities.list(1)
    assert analysis.bundle(1, item["id"])[0]["cycling"] is not None
    assert trends.day(1, TODAY) is not None
    assert _work.activities_pass(1) == 0


def test_health_kinds_are_fetched_each_on_its_own_and_the_day_completes(fake):
    assert _work.health_pass(1, TODAY, TODAY) is True
    assert [c[1] for c in fake if c[0] == "health"] == [(k,) for k in garmin.HEALTH_KINDS]
    assert health.days(1, TODAY, TODAY)[0]["resting_hr"] == 50
    fake.clear()
    _work.health_pass(1, TODAY, TODAY)
    assert fake == []  # nothing missing, nothing asked


def test_the_morning_window_in_the_athletes_time(fake):
    assert not api.health_due(1, datetime(2026, 1, 6, 5, 59, tzinfo=TZ))
    assert api.health_due(1, datetime(2026, 1, 6, 6, 0, tzinfo=TZ))
    assert not api.health_due(1, datetime(2026, 1, 6, 10, 0, tzinfo=TZ))
    assert api.health_due(1, datetime(2026, 1, 6, 10, 0, tzinfo=TZ), opening_app=True)
    _runs.set_state(1, health_done_date=TODAY.isoformat())
    assert not api.health_due(1, datetime(2026, 1, 6, 7, 0, tzinfo=TZ))


def test_history_runs_once_with_90_days(fake):
    _work.history(1)
    assert ("search", 90) in fake and _runs.state(1)["history_done"] == 1
    assert any(c[0] == "health" and (c[3] - c[2]).days >= 0 for c in fake)


def test_refresh_does_not_run_twice_at_once(fake):
    lock = _runs.lock(1)
    lock.acquire()
    try:
        assert api.refresh(1) is False
    finally:
        lock.release()
    assert api.refresh(1) is True and api.status(1)["last_open_sync_utc"]


def test_numbers_saved_during_a_sync_are_worked_out_once_it_ends(fake, monkeypatch):
    import threading

    done = threading.Event()
    monkeypatch.setattr(analysis, "reprocess_from", lambda a, d: None)
    monkeypatch.setattr(_work, "refresh_after", lambda a, d: done.set())
    lock = _runs.lock(1)
    lock.acquire()
    try:
        api.on_values_changed(1, TODAY)
        assert not done.wait(0.2)  # waits for the running sync instead of being dropped
    finally:
        lock.release()
    assert done.wait(5)


def test_sync_matches_only_newly_stored_rides(fake, monkeypatch):
    # Pre-existing unmatched named ride on the planned day
    old_rel = "fit/1/old_named.fit"
    old_path = platform.data_path() / old_rel
    old_path.parent.mkdir(parents=True, exist_ok=True)
    old_path.write_bytes(fit_samples.workout_ride())
    old_id = activities.add_from_fit(1, "old_named", old_rel, {"activityName": "Old Ramp"})
    ride_day = date.fromisoformat(activities.get(1, old_id)["local_date"])

    # Two planned sessions with that workout name on the same day
    wid = calendar.save_workout(
        1,
        None,
        calendar.Workout(
            name="Made-up ramp",
            intent="hard",
            items=[calendar.Step(type="active", duration_kind="time", duration_s=1800)],
        ),
        ride_day,
    )
    s1 = calendar.schedule(1, wid, ride_day, ride_day)
    s2 = calendar.schedule(1, wid, ride_day, ride_day)

    # Sync brings in one new named ride
    new_rel = "fit/1/new_named.fit"
    (platform.data_path() / new_rel).write_bytes(fit_samples.workout_ride())
    pending = [{"garmin_activity_id": "new_named", "fit_path": new_rel, "summary": {"activityName": "New Ramp"}}]
    monkeypatch.setattr(garmin, "download_pending", lambda a: [pending.pop()] if pending else [])

    assert _work.activities_pass(1) == 1
    new_id = next(a["id"] for a in activities.list(1) if a["id"] != old_id)
    assert calendar.session(1, s1, ride_day).activity_id == new_id
    assert calendar.session(1, s2, ride_day).activity_id is None


def test_sync_storing_nothing_does_not_call_match(fake, monkeypatch):
    monkeypatch.setattr(garmin, "download_pending", lambda a: [])
    called = []
    monkeypatch.setattr(calendar, "match", lambda *args, **kwargs: called.append((args, kwargs)) or 0)
    assert _work.activities_pass(1) == 0
    assert called == []


def test_tick_catches_up_older_processing_version_without_garmin_key(fake, monkeypatch):
    refreshed = []
    monkeypatch.setattr(analysis, "catch_up", lambda a: TODAY if a == 1 else None)
    monkeypatch.setattr(trends, "refresh_from", lambda a, d: refreshed.append(("trends", a, d)))
    monkeypatch.setattr(_work.dataprofile, "refresh", lambda a: refreshed.append(("profile", a)))
    monkeypatch.setattr(garmin, "has_key", lambda a: False)
    monkeypatch.setattr(platform, "backup_if_due", lambda: None)
    api.tick()
    assert refreshed == [("trends", 1, TODAY), ("profile", 1)]


def test_activities_pass_with_no_new_rides_still_catches_up_older_version(fake, monkeypatch):
    monkeypatch.setattr(garmin, "download_pending", lambda a: [])
    refreshed = []
    monkeypatch.setattr(analysis, "catch_up", lambda a: TODAY if a == 1 else None)
    monkeypatch.setattr(trends, "refresh_from", lambda a, d: refreshed.append(("trends", a, d)))
    monkeypatch.setattr(_work.dataprofile, "refresh", lambda a: refreshed.append(("profile", a)))
    assert _work.activities_pass(1) == 0
    assert refreshed == [("trends", 1, TODAY), ("profile", 1)]


def test_catch_up_if_needed_is_noop_when_nothing_is_outdated(fake, monkeypatch):
    refreshed = []
    monkeypatch.setattr(analysis, "catch_up", lambda a: None)
    monkeypatch.setattr(trends, "refresh_from", lambda a, d: refreshed.append(("trends", a, d)))
    monkeypatch.setattr(_work.dataprofile, "refresh", lambda a: refreshed.append(("profile", a)))
    assert _work.catch_up_if_needed(1) is False
    assert refreshed == []
