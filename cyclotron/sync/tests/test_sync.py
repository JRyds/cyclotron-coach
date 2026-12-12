"""sync orchestration with Garmin's side replaced (the garmin module's own tests cover the calls): new activities
are stored, processed and refreshed; health kinds each on their own; the morning window; history once."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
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
