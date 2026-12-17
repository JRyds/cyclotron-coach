"""Shared web test fixtures: a test client with Garmin and sync stubbed, and a signed-in, set-up athlete."""

import re

import pytest
from fastapi.testclient import TestClient

from cyclotron.garmin import api as garmin
from cyclotron.sync import api as sync
from cyclotron.web import api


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
                                   "birth_date": "1980-05-01", "weight": "74", "ftp": "250", "ftp_method": "test_20m",
                                   "max_hr": "185", "max_hr_method": "hard_ride", "garmin_key": "garmin-key",
                                   "power_meter": "1"}, "/setup")  # fmt: skip
    assert "Step 2 of 8" in page.text
    return client
