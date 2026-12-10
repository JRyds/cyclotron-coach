"""garmin: activities by status, health kept whole per kind, no estimates, 401 retried once (v1 sync tests)."""

import io
import json
import zipfile
from datetime import date

import pytest
from garmin_personal_api import HttpError

from cyclotron.garmin import _client, api
from cyclotron.platform import api as platform

TODAY = date(2026, 12, 10)


def http(code: int) -> HttpError:
    return HttpError(status_code=code, method="GET", url="https://example.invalid", response_text="")


def _zip(content: bytes) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("123_ACTIVITY.fit", content)
    return buffer.getvalue()


class FakeClient:
    calls: list = []
    fail_download: set = set()
    unauthorised_once = False

    def __init__(self, athlete_id, key, force_refresh):
        self.force_refresh = force_refresh

    def close(self):
        pass

    def _note(self, name, *args):
        FakeClient.calls.append((name, *args))
        if FakeClient.unauthorised_once and not self.force_refresh:
            FakeClient.unauthorised_once = False
            raise http(401)

    def search_activities(self, start, limit, start_date, end_date):
        self._note("search", start_date, end_date)
        return [{"activityId": 1, "startTimeGMT": "2026-12-09 08:00:00", "activityType": {"typeKey": "road_biking"}},
                {"activityId": 2, "startTimeGMT": "2026-12-10 08:00:00"}]  # fmt: skip

    def download_activity(self, garmin_id):
        self._note("download", garmin_id)
        if garmin_id in FakeClient.fail_download:
            raise http(500)
        return _zip(b"\x0e\x10" + b"\x00" * 6 + b".FIT")

    def get_daily_sleep_summaries(self, s, e):
        self._note("sleep", s, e)
        return [{"calendarDate": "2026-12-09", "sleepTimeSeconds": 27000}, {"calendarDate": "2026-12-10",
                 "sleepTimeSeconds": 0}]  # fmt: skip

    def get_daily_hrv_summaries(self, s, e):
        self._note("hrv", s, e)
        return [{"calendarDate": "2026-12-10", "lastNightAvg": 55}]

    def get_daily_summaries(self, s, e):
        self._note("summary", s, e)
        return {"data": [{"calendarDate": "2026-12-10", "heartRate": {"restingValue": 48}}]}

    def get_user_profile_settings(self):
        self._note("profile")
        return {}


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    FakeClient.calls, FakeClient.fail_download, FakeClient.unauthorised_once = [], set(), False
    monkeypatch.setattr(_client, "client_factory", FakeClient)
    api.set_key(1, "garmin-key", date(2027, 1, 1))


def test_activities_are_searched_over_7_days_and_downloaded_by_status():
    assert api.search_activities(1, TODAY) == 2
    assert api.search_activities(1, TODAY) == 0  # known ids are skipped
    assert FakeClient.calls[0] == ("search", date(2026, 12, 3), TODAY)
    FakeClient.fail_download = {"2"}
    done = api.download_pending(1)
    assert [d["garmin_activity_id"] for d in done] == ["1"]
    assert (platform.data_path() / done[0]["fit_path"]).read_bytes().endswith(b".FIT")
    assert api.status(1, TODAY)["failed_downloads"][0]["garmin_activity_id"] == "2"
    FakeClient.fail_download = set()
    assert [d["garmin_activity_id"] for d in api.download_pending(1)] == ["2"]  # a failed one is retried


def test_health_kinds_are_fetched_on_their_own_and_kept_whole():
    found = api.fetch_health(1, ("sleep", "hrv", "summary"), date(2026, 12, 9), TODAY)
    assert set(found["2026-12-10"]) == {"hrv", "summary"}  # a night with no sleep figure is no sleep
    assert set(found["2026-12-09"]) == {"sleep"}
    assert api.missing_days(1, "sleep", date(2026, 12, 9), TODAY) == [TODAY]
    with platform.connect() as conn:
        raw = conn.execute("SELECT data_json FROM garmin_health_raw WHERE kind = 'hrv' AND status = 'found'").fetchone()
    assert json.loads(raw[0]) == [{"calendarDate": "2026-12-10", "lastNightAvg": 55}]


def test_no_estimates_are_fetched():
    """JP: Body Battery, stress, Sleep Score, VO2 max and fitness age are never asked for."""
    from cyclotron.garmin import _fetch

    assert set(_fetch.RANGE_KINDS) == {"sleep", "hrv", "summary"}
    source = _fetch.__file__ and open(_fetch.__file__).read()
    for call in ("body_battery", "get_daily_stress", "get_daily_vo2_max", "get_fitness_age"):
        assert call not in source


def test_401_retries_once_with_a_fresh_token_and_key_status():
    FakeClient.unauthorised_once = True
    assert api.check_key(1) is None
    assert [c[0] for c in FakeClient.calls] == ["profile", "profile"]
    assert api.status(1, TODAY)["level"] == "ok"
    assert api.status(1, date(2026, 12, 28))["level"] == "warning"
    assert api.status(1, date(2027, 1, 2))["level"] == "error"
    assert api.status(2, TODAY)["level"] == "missing"
