"""End-to-end M3 slice 5 test: fake client -> Coach chat -> plan card -> Accept -> Calendar."""

import json
import re
from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _client, _schema
from cyclotron.coach import api as coach
from cyclotron.coach.tests.test_coach import Fake
from cyclotron.garmin import api as garmin
from cyclotron.settings import api as settings
from cyclotron.sync import api as sync
from cyclotron.web import api as web


def _today(athlete_id: int = 1) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m
    return m.group(1)


def _easy_workout(name: str = "Chat Easy Spin") -> dict:
    return {
        "name": name,
        "intent": "easy",
        "items": [
            {
                "item": "step",
                "type": "active",
                "duration_kind": "time",
                "duration_s": 1800,
                "target": {"kind": "power_pct_ftp", "low_pct": 55, "high_pct": 65},
            }
        ],
    }


def test_chat_plan_card_accept_appears_on_calendar_end_to_end(monkeypatch):
    monkeypatch.setattr(garmin, "check_key", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_key_saved", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_open", lambda athlete_id: False)
    f = Fake()
    monkeypatch.setattr(_client, "client", lambda key: f)

    with TestClient(web.create_app(background=False)) as client:
        signup = client.get("/signup")
        client.post(
            "/signup",
            data={
                "csrf_token": _csrf(signup.text),
                "username": "jp",
                "password": "a long password 1",
                "again": "a long password 1",
            },
            follow_redirects=True,
        )
        setup = client.get("/setup")
        client.post(
            "/setup",
            data={
                "csrf_token": _csrf(setup.text),
                "name": "JP",
                "time_zone": "Europe/Berlin",
                "sex": "male",
                "birth_date": "1980-05-01",
                "weight": "74",
                "ftp": "250",
                "max_hr": "185",
                "garmin_key": "garmin-key",
                "power_meter": "1",
            },
            follow_redirects=True,
        )
        settings.set("anthropic_key", "sk-test")

        today = _today(1)
        monday = today - timedelta(days=today.weekday())
        _, win_end = calendar.window(today)
        target_day = min(today + timedelta(days=1), win_end)

        plan_dict = {
            "window": {"from": today.isoformat(), "to": win_end.isoformat()},
            "weeks": [
                {
                    "start": monday.isoformat(),
                    "reason": "Build from your typical week while no recent rides are logged.",
                    "basis": {"typical_week": True},
                    "figures": [],
                }
            ],
            "workouts": {"A": _easy_workout()},
            "changes": [{"kind": "add", "date": target_day.isoformat(), "workout": "A"}],
            "own_sessions": [],
        }
        card = _schema.Action(
            kind="plan",
            summary="Easy spin this week",
            reason="Start steadily.",
            content=json.dumps(plan_dict),
        )
        f.replies = [_schema.Reply(text="Here is a simple week.", figures=[], action=card)]

        chat_page = client.get("/coach")
        resp = client.post(
            "/coach",
            data={"csrf_token": _csrf(chat_page.text), "text": "plan next week"},
            follow_redirects=True,
        )
        assert resp.status_code == 200
        assert "Easy spin this week" in resp.text
        assert "Chat Easy Spin" in resp.text
        assert ">Accept<" in resp.text and ">Decline<" in resp.text

        open_card = coach.open_plan(1)
        assert open_card is not None
        assert calendar.sessions(1, today, win_end, today) == []

        accepted = client.post(
            f"/cards/{open_card['id']}",
            data={"csrf_token": _csrf(resp.text), "accept": "1", "back": "/calendar"},
            follow_redirects=True,
        )
        assert accepted.status_code == 200
        assert "Plan accepted: 1 session added." in accepted.text
        assert "Chat Easy Spin" in accepted.text
        sessions = calendar.sessions(1, today, win_end, today)
        assert len(sessions) == 1 and sessions[0].name == "Chat Easy Spin"
