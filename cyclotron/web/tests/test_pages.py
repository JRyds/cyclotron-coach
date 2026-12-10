"""The pages end to end with FastAPI's test client: sign-up, first-login setup, Home, Activities and the activity
page. Garmin and the coach are stood in for at their interfaces; nothing leaves the machine."""

import re

import pytest
from fastapi.testclient import TestClient

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.coach import api as coach
from cyclotron.garmin import api as garmin
from cyclotron.platform import api as platform
from cyclotron.sync import api as sync
from cyclotron.web import api
from tests import fit_samples


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(garmin, "check_key", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_key_saved", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_open", lambda athlete_id: False)
    with TestClient(api.create_app(background=False)) as c:
        yield c


def token(page) -> str:
    return re.search(r'name="csrf_token" value="([^"]+)"', page.text).group(1)


def post(c, path: str, data: dict, page_path: str):
    return c.post(path, data={**data, "csrf_token": token(c.get(page_path))}, follow_redirects=True)


@pytest.fixture
def signed_in(client):
    post(client, "/signup", {"username": "jp", "password": "a long password 1", "again": "a long password 1"},
         "/signup")  # fmt: skip
    page = post(client, "/setup", {"name": "JP", "time_zone": "Europe/Berlin", "sex": "male",
                                   "birth_date": "1980-05-01", "ftp": "250", "max_hr": "185",
                                   "garmin_key": "garmin-key", "power_meter": "1"}, "/setup")  # fmt: skip
    assert "Getting to know you" in page.text
    return client


def test_login_needed_and_first_account_signs_up(client):
    assert client.get("/", follow_redirects=False).headers["location"] == "/login"
    assert "Create an account" in client.get("/login").text  # no account yet: sign-up first


def test_forms_without_the_token_are_refused(client):
    assert client.post("/login", data={"username": "x", "password": "y"}).status_code == 403


def test_home_shows_its_parts_with_no_data_yet(signed_in):
    page = signed_in.get("/")
    assert page.status_code == 200
    for words in ("For you", "This morning", "Your figures", "Intensity mix", "Latest activities",
                  "No data from Garmin", "No weight from Garmin", "Finish getting to know the coach"):  # fmt: skip
        assert words in page.text


def ride() -> int:
    path = platform.data_path() / "fit/1/1.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    aid = activities.add_from_fit(1, "1", "fit/1/1.fit", {})
    analysis.process(1, aid)
    return aid


def test_activity_page_asks_for_a_label_then_coaches(signed_in, monkeypatch):
    aid = ride()
    page = signed_in.get(f"/activities/{aid}")
    assert "Label the ride first" in page.text and "Open in Garmin Connect" in page.text
    post(signed_in, f"/activities/{aid}/input", {"label": "group", "rpe": "6"}, f"/activities/{aid}")
    page = signed_in.get(f"/activities/{aid}")
    assert "Get coaching" in page.text
    called = []
    monkeypatch.setattr(coach, "start", lambda athlete_id, activity_id: called.append(activity_id) or "note")
    post(signed_in, f"/activities/{aid}/coach", {}, f"/activities/{aid}")
    assert called == [aid]
    listing = signed_in.get("/activities")
    assert listing.status_code == 200 and f"/activities/{aid}" in listing.text


def test_coach_paused_shows_its_reason(signed_in, monkeypatch):
    aid = ride()
    post(signed_in, f"/activities/{aid}/input", {"label": "group"}, f"/activities/{aid}")
    page = post(signed_in, f"/activities/{aid}/coach", {}, f"/activities/{aid}")
    assert "Anthropic key" in page.text  # no key saved: the coach says so and nothing breaks


def test_settings_and_coach_pages_open(signed_in):
    assert "Coach model and Anthropic key" in signed_in.get("/settings").text  # the first account is admin
    assert signed_in.get("/coach").status_code == 200
    assert signed_in.get("/healthz").json() == {"ok": True, "data_dir_writable": True}
