"""M3 slice 6 tests: Plan ahead button on Calendar, planning chat, titles, input-level & paused behaviour."""

import json
import re
from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _client, _schema, api as coach
from cyclotron.coach.tests.test_coach import Fake
from cyclotron.garmin import api as garmin
from cyclotron.settings import api as settings
from cyclotron.sync import api as sync
from cyclotron.web import api as web

HELP_LINE = "Ask the coach to plan up to the end of next week. Nothing is sent until you press Send."


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m
    return m.group(1)


def _today(athlete_id: int = 1) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _signup_and_setup(client: TestClient, username: str, name: str) -> None:
    signup = client.get("/signup")
    client.post(
        "/signup",
        data={
            "csrf_token": _csrf(signup.text),
            "username": username,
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
            "name": name,
            "time_zone": "Europe/Berlin",
            "sex": "male",
            "birth_date": "1980-05-01",
            "weight": "74",
            "ftp": "250",
            "ftp_method": "test_20m",
            "max_hr": "185",
            "max_hr_method": "hard_ride",
            "garmin_key": "garmin-key",
            "power_meter": "1",
        },
        follow_redirects=True,
    )


def _stub_external(monkeypatch, fake: Fake) -> None:
    monkeypatch.setattr(garmin, "check_key", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_key_saved", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_open", lambda athlete_id: False)
    monkeypatch.setattr(_client, "client", lambda key: fake)


def _plan_reply(today: date) -> _schema.Reply:
    _, win_end = calendar.window(today)
    target_day = min(today + timedelta(days=1), win_end)
    week_start = target_day - timedelta(days=target_day.weekday())
    plan_dict = {
        "window": {"from": today.isoformat(), "to": win_end.isoformat()},
        "weeks": [
            {
                "start": week_start.isoformat(),
                "reason": "Build from your typical week while no recent rides are logged.",
                "basis": {"typical_week": True},
                "figures": [],
            }
        ],
        "workouts": {
            "w1": {
                "name": "Plan Ahead Spin",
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
        },
        "changes": [{"kind": "add", "date": target_day.isoformat(), "workout": "w1"}],
        "own_sessions": [],
    }
    return _schema.Reply(
        text="Here is a one-week plan.",
        action=_schema.Action(
            kind="plan",
            summary="One-week easy plan",
            reason="Based on your typical week.",
            content=json.dumps(plan_dict),
        ),
    )


def test_plan_ahead_post_creates_thread_without_call_and_isolates_athletes(monkeypatch):
    f = Fake()
    _stub_external(monkeypatch, f)
    app = web.create_app(background=False)

    with TestClient(app) as c1:
        _signup_and_setup(c1, "jp", "JP")
        cal = c1.get("/calendar")
        resp = c1.post("/calendar/plan-ahead", data={"csrf_token": _csrf(cal.text)}, follow_redirects=False)
        assert resp.status_code == 303
        loc = resp.headers["location"]
        m = re.fullmatch(r"/coach\?thread=(\d+)", loc)
        assert m, f"unexpected redirect: {loc}"
        tid = int(m.group(1))

        assert len(f.sent) == 0
        t = coach.thread(1, thread_id=tid)
        assert t is not None
        assert t["kind"] == "plan"
        assert t["messages"] == []

    with TestClient(app) as c2:
        _signup_and_setup(c2, "other", "Other")
        other_page = c2.get(f"/coach?thread={tid}")
        assert other_page.status_code == 200
        assert HELP_LINE not in other_page.text
        assert "Start a new conversation" in other_page.text


def test_plan_thread_shows_heading_and_help_but_general_thread_does_not(monkeypatch):
    f = Fake()
    _stub_external(monkeypatch, f)

    with TestClient(web.create_app(background=False)) as client:
        _signup_and_setup(client, "jp", "JP")
        settings.set("anthropic_key", "sk-test")

        cal = client.get("/calendar")
        plan_page = client.post("/calendar/plan-ahead", data={"csrf_token": _csrf(cal.text)}, follow_redirects=True)
        assert plan_page.status_code == 200
        assert "Plan ahead</h2>" in plan_page.text
        assert HELP_LINE in plan_page.text
        assert '<textarea id="text" name="text" rows="3"></textarea>' in plan_page.text

        f.replies.append(_schema.Reply(text="Take it easy today."))
        coach_home = client.get("/coach")
        gen_page = client.post(
            "/coach",
            data={"csrf_token": _csrf(coach_home.text), "text": "How is my form?"},
            follow_redirects=True,
        )
        assert gen_page.status_code == 200
        assert "Conversation</h2>" in gen_page.text
        assert HELP_LINE not in gen_page.text


def test_plan_thread_at_questions_level_gets_plan_part_unlike_general_chat(monkeypatch):
    f = Fake()
    _stub_external(monkeypatch, f)

    with TestClient(web.create_app(background=False)) as client:
        _signup_and_setup(client, "jp", "JP")
        settings.set("anthropic_key", "sk-test")
        athletes.set_coach_settings(1, {"input_level": "questions"})

        cal = client.get("/calendar")
        plan_page = client.post("/calendar/plan-ahead", data={"csrf_token": _csrf(cal.text)}, follow_redirects=True)
        tid = int(re.search(r'name="thread" value="(\d+)"', plan_page.text).group(1))

        f.replies.append(_plan_reply(_today(1)))
        sent = client.post(
            "/coach",
            data={"csrf_token": _csrf(plan_page.text), "thread": str(tid), "text": "Plan next week please"},
            follow_redirects=True,
        )
        assert sent.status_code == 200
        assert len(f.sent) == 1
        assert f.sent[0]["output_config"]["effort"] == "high"
        plan_pkg = json.loads(f.sent[0]["messages"][0]["content"][1]["text"])["package"]
        assert "plan" in plan_pkg
        open_card = coach.open_plan(1)
        assert open_card is not None
        assert open_card["proposal"]["summary"] == "One-week easy plan"

        f.replies.append(_schema.Reply(text="Plain chat reply."))
        coach_home = client.get("/coach")
        gen_sent = client.post(
            "/coach",
            data={"csrf_token": _csrf(coach_home.text), "text": "Plan next week please"},
            follow_redirects=True,
        )
        assert gen_sent.status_code == 200
        assert len(f.sent) == 2
        gen_pkg = json.loads(f.sent[1]["messages"][0]["content"][1]["text"])["package"]
        assert "plan" not in gen_pkg


def test_chats_lists_plan_threads_with_title(monkeypatch):
    f = Fake()
    _stub_external(monkeypatch, f)

    with TestClient(web.create_app(background=False)) as client:
        _signup_and_setup(client, "jp", "JP")
        settings.set("anthropic_key", "sk-test")

        tid = coach.new_plan_thread(1)
        listed = coach.chats(1)
        assert len(listed) == 1
        assert listed[0]["id"] == tid
        assert listed[0]["kind"] == "plan"
        assert listed[0]["title"] == "Plan ahead"

        f.replies.extend([_schema.Reply(text="Let's plan next week."), _schema.Reply(text="Could be fatigue.")])
        coach.chat(1, "Build for my May sportive", thread_id=tid)
        coach.chat(1, "Why was my HR high?")

        listed = coach.chats(1)
        by_id = {c["id"]: c for c in listed}
        assert by_id[tid]["title"] == "Plan ahead: Build for my May sportive"
        gen = next(c for c in listed if c["kind"] == "general")
        assert gen["title"] == "Why was my HR high?"

        page = client.get("/coach")
        assert "Plan ahead: Build for my May sportive" in page.text


def test_calendar_plan_ahead_button_appears_once_across_months_and_views(monkeypatch):
    f = Fake()
    _stub_external(monkeypatch, f)

    with TestClient(web.create_app(background=False)) as client:
        _signup_and_setup(client, "jp", "JP")
        for url in (
            "/calendar",
            "/calendar?view=month&date=2025-06-01",
            "/calendar?view=month&date=2027-02-01",
            "/calendar?view=week",
        ):
            page = client.get(url)
            assert page.status_code == 200
            assert page.text.count('action="/calendar/plan-ahead"') == 1
            assert page.text.count(">Plan ahead</button>") == 1


def test_plan_ahead_opens_when_no_key_or_paused_and_send_shows_existing_message(monkeypatch):
    f = Fake()
    _stub_external(monkeypatch, f)

    with TestClient(web.create_app(background=False)) as client:
        _signup_and_setup(client, "jp", "JP")

        cal = client.get("/calendar")
        plan_page = client.post("/calendar/plan-ahead", data={"csrf_token": _csrf(cal.text)}, follow_redirects=True)
        assert plan_page.status_code == 200
        assert "Plan ahead</h2>" in plan_page.text
        tid = int(re.search(r'name="thread" value="(\d+)"', plan_page.text).group(1))

        no_key = client.post(
            "/coach",
            data={"csrf_token": _csrf(plan_page.text), "thread": str(tid), "text": "Plan next week"},
            follow_redirects=True,
        )
        assert no_key.status_code == 200
        assert "The coach isn&#39;t set up yet: the admin needs to add an Anthropic key in Settings." in no_key.text
        assert len(f.sent) == 0

        settings.set("coach_paused", "Coaching has paused: the Anthropic credit has run out.")
        paused_open = client.post("/calendar/plan-ahead", data={"csrf_token": _csrf(cal.text)}, follow_redirects=True)
        assert paused_open.status_code == 200
        assert "Plan ahead</h2>" in paused_open.text
        assert "Coaching has paused: the Anthropic credit has run out." in paused_open.text
        assert len(f.sent) == 0
