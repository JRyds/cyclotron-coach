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
    assert "About your riding" in page.text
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
                  "No data from Garmin", "No weight from Garmin", "Finish setup"):  # fmt: skip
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
    assert "Save and get coaching" in page.text and "Open in Garmin Connect" in page.text
    post(signed_in, f"/activities/{aid}/input", {"label": "group", "rpe": "6"}, f"/activities/{aid}")
    page = signed_in.get(f"/activities/{aid}")
    assert "Save and get coaching" in page.text
    called = []
    monkeypatch.setattr(coach, "start", lambda athlete_id, activity_id: called.append(activity_id) or "note")
    post(signed_in, f"/activities/{aid}/input", {"label": "group", "rpe": "7"}, f"/activities/{aid}")
    assert called == []  # plain Save doesn't coach
    post(signed_in, f"/activities/{aid}/input", {"label": "group", "then": "coach"}, f"/activities/{aid}")
    assert called == [aid]  # one step: saved and coached
    listing = signed_in.get("/activities")
    assert listing.status_code == 200 and f"/activities/{aid}" in listing.text


def test_coach_paused_shows_its_reason(signed_in, monkeypatch):
    aid = ride()
    page = post(signed_in, f"/activities/{aid}/input", {"label": "group", "then": "coach"}, f"/activities/{aid}")
    assert "Anthropic key" in page.text  # no key saved: the coach says so and nothing breaks


def test_settings_and_coach_pages_open(signed_in):
    page = signed_in.get("/settings").text
    assert "Coach model and Anthropic key" in page  # the first account is admin
    assert "Garmin key saved" in page and "Event log" in page
    assert signed_in.get("/coach").status_code == 200
    assert signed_in.get("/healthz").json() == {"ok": True, "data_dir_writable": True}


def test_profile_form_saves_the_mix_and_shows_it_again(signed_in):
    data = {"first": "1", "intensity_mix": "pyramidal", "company": "solo", "day_Monday": "1", "day_Saturday": "1",
            "long_day": "Saturday", "bike0": "Roubaix", "no_injuries": "1", "goal_type": "general",
            "goal_text": "Ride stronger", "input_level": "suggestions", "other": "Strength work\nWalking"}  # fmt: skip
    page = post(signed_in, "/settings/profile", data, "/setup/profile")
    assert "Finish setup" not in page.text and "No mix chosen" not in page.text  # back on Home with the mix set
    again = signed_in.get("/settings/profile").text
    assert 'value="pyramidal" selected' in again and "Roubaix" in again and "Strength work" in again


def test_sign_up_closes_itself_at_the_second_account(signed_in):
    signed_in.post("/logout", data={"csrf_token": token(signed_in.get("/"))})
    post(signed_in, "/signup", {"username": "sofia", "password": "another long pass 2", "again": "another long pass 2"},
         "/signup")  # fmt: skip
    signed_in.post("/logout", data={"csrf_token": token(signed_in.get("/setup"))})
    assert signed_in.get("/signup", follow_redirects=False).status_code in (302, 303, 307)


def test_open_questions_show_once_with_why_asked(signed_in, monkeypatch):
    aid = ride()
    activities.set_input(1, aid, label="group")
    q = {"id": 7, "kind": "question", "role": "coach", "text": "Was the stop planned?", "paired": False, "open": True,
         "answer": None, "body": {"changes": "how the second hour reads"}, "actions": [], "package_id": None}  # fmt: skip
    found = {"id": 1, "messages": [q], "questions": [q], "has_note": False, "note_stale": False, "note_due": False}
    monkeypatch.setattr(coach, "thread", lambda athlete_id, activity_id=None, thread_id=None: found)
    monkeypatch.setattr(coach, "seen", lambda athlete_id, thread_id: None)
    page = signed_in.get(f"/activities/{aid}").text
    assert page.count("Was the stop planned?") == 1 and "asking: how the second hour reads" in page
