"""Web tests for Plan & Roadmap UX polish (v2.6.3)."""

import json
import re

import pytest
from fastapi.testclient import TestClient

from cyclotron.coach import api as coach
from cyclotron.garmin import api as garmin
from cyclotron.platform import api as platform
from cyclotron.sync import api as sync
from cyclotron.web import api as web
from tools import seed_plan_card


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m, "csrf_token not found"
    return m.group(1)


@pytest.fixture
def signed_in(monkeypatch):
    monkeypatch.setattr(garmin, "check_key", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_key_saved", lambda athlete_id: None)
    monkeypatch.setattr(sync, "on_open", lambda athlete_id: False)
    with TestClient(web.create_app(background=False)) as c:
        tok = _csrf(c.get("/signup").text)
        c.post(
            "/signup",
            data={"csrf_token": tok, "username": "jp", "password": "a long password 1", "again": "a long password 1"},
            follow_redirects=True,
        )
        tok = _csrf(c.get("/setup").text)
        c.post(
            "/setup",
            data={
                "csrf_token": tok,
                "name": "JP",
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
        yield c


def _sample_roadmap_content() -> dict:
    return {
        "goal_label": "160 W in Power Z2",
        "goal_date": "2027-04-30",
        "discipline": "figure",
        "weeks": [
            {
                "week_start": "2026-12-14",
                "phase": "base",
                "block_label": "Base 1",
                "week_in_block": 1,
                "block_weeks": 2,
                "focus": "Restart steady aerobic riding",
                "load_direction": "build",
                "key_archetypes": ["endurance:L1"],
            },
            {
                "week_start": "2026-12-21",
                "phase": "base",
                "block_label": "Base 1",
                "week_in_block": 2,
                "block_weeks": 2,
                "focus": "Hold aerobic base volume",
                "load_direction": "hold",
                "key_archetypes": ["endurance:L1"],
            },
            {
                "week_start": "2026-12-28",
                "phase": "build",
                "block_label": "Build 1",
                "week_in_block": 1,
                "block_weeks": 1,
                "focus": "Introduce tempo and sweet spot",
                "load_direction": "build",
                "key_archetypes": ["sweet_spot:L1"],
            },
        ],
    }


def _seed_roadmap_card(athlete_id: int = 1) -> tuple[int, int]:
    tid = coach.new_plan_thread(athlete_id)
    now = platform.utc_now()
    proposal = {
        "kind": "roadmap",
        "summary": "Three-week roadmap to 160 W in Power Z2.",
        "reason": "Starts with base work before build.",
        "content": _sample_roadmap_content(),
    }
    with platform.connect() as conn:
        mid = int(
            conn.execute(
                "INSERT INTO coach_messages (athlete_id, thread_id, role, kind, text, created_utc) "
                "VALUES (?, ?, 'coach', 'chat', 'Here is your roadmap.', ?)",
                (athlete_id, tid, now),
            ).lastrowid
        )
        aid = int(
            conn.execute(
                "INSERT INTO coach_actions (athlete_id, message_id, kind, proposal_json, status) "
                "VALUES (?, ?, 'roadmap', ?, 'open')",
                (athlete_id, mid, json.dumps(proposal)),
            ).lastrowid
        )
    return tid, aid


def test_accepting_plan_card_from_coach_redirects_to_calendar(signed_in):
    tid, action_id = seed_plan_card.seed(1)
    chat = signed_in.get(f"/coach?thread={tid}")
    resp = signed_in.post(
        f"/cards/{action_id}",
        data={"csrf_token": _csrf(chat.text), "accept": "1", "back": f"/coach?thread={tid}"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == "/calendar"


def test_roadmap_card_renders_month_grid_popout_and_accept_button(signed_in):
    tid, aid = _seed_roadmap_card(1)
    html = signed_in.get(f"/coach?thread={tid}").text
    assert "160 W in Power Z2 · by 30 Apr 2027 · 3 weeks" in html
    assert '<div class="rm-month">Dec</div>' in html
    assert '<span class="rm-date">14 Dec</span>' in html
    assert '<span class="rm-date">28 Dec</span>' in html
    assert 'data-rm-title="Week of 14 Dec · Base 1 · Wk 1/2"' in html
    assert 'data-rm-sessions="Steady Endurance L1"' in html or "Endurance L1" in html
    assert 'class="rm-popout"' in html
    assert "Accept &amp; plan next 2 weeks" in html
    assert f"/cards/{aid}" in html

    # Accepting the roadmap also renders the grid on Progress
    assert coach.decide(1, aid, True) is True
    prog = signed_in.get("/progress").text
    assert "Current training phase" in prog
    assert "data-roadmap" in prog


def test_roadmap_header_deduplicates_goal_date_when_already_in_label():
    from cyclotron.web import _roadmap_view

    content = _sample_roadmap_content()
    content["goal_label"] = "160 W at Power Z2 by 30 April 2027"
    grid = _roadmap_view.build_grid(content)
    assert grid is not None
    assert grid["header"] == "160 W at Power Z2 by 30 April 2027 · 3 weeks"
    assert "by 30 Apr 2027" not in grid["header"]


def test_roadmap_accept_and_plan_triggers_followup_chat(signed_in, monkeypatch):
    tid, aid = _seed_roadmap_card(1)
    called: list[tuple] = []

    def fake_chat(athlete_id, text, thread_id=None, kind="general"):
        called.append((athlete_id, text, thread_id, kind))
        return thread_id or tid

    monkeypatch.setattr(coach, "chat", fake_chat)
    chat = signed_in.get(f"/coach?thread={tid}")
    resp = signed_in.post(
        f"/cards/{aid}",
        data={
            "csrf_token": _csrf(chat.text),
            "then": "plan",
            "thread": str(tid),
            "back": f"/coach?thread={tid}",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == f"/coach?thread={tid}#end"
    assert coach.active_roadmap(1) is not None
    assert len(called) == 1 and called[0][2] == tid and called[0][3] == "plan"


def test_roadmap_accept_and_plan_keeps_roadmap_when_followup_fails(signed_in, monkeypatch):
    tid, aid = _seed_roadmap_card(1)

    def fail_chat(*_a, **_kw):
        raise coach.CoachPaused("Paused for test.")

    monkeypatch.setattr(coach, "chat", fail_chat)
    chat = signed_in.get(f"/coach?thread={tid}")
    resp = signed_in.post(
        f"/cards/{aid}",
        data={
            "csrf_token": _csrf(chat.text),
            "then": "plan",
            "thread": str(tid),
            "back": f"/coach?thread={tid}",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert coach.active_roadmap(1) is not None
    assert "Paused for test." in resp.text


def test_coach_starter_buttons_adapt_to_active_roadmap_and_submit(signed_in, monkeypatch):
    page1 = signed_in.get("/coach").text
    assert "Build my training roadmap" in page1
    assert "Plan my next two weeks" in page1

    tid = coach.new_plan_thread(1)
    empty_plan = signed_in.get(f"/coach?thread={tid}").text
    assert "Build my training roadmap" in empty_plan

    called: list[tuple] = []

    def fake_chat(athlete_id, text, thread_id=None, kind="general"):
        called.append((athlete_id, text, thread_id, kind))
        return thread_id or tid

    monkeypatch.setattr(coach, "chat", fake_chat)
    resp = signed_in.post(
        "/coach",
        data={
            "csrf_token": _csrf(page1),
            "starter": "Build my training roadmap based on my profile and goals.",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert len(called) == 1 and called[0][1].startswith("Build my training roadmap") and called[0][3] == "plan"

    _, aid = _seed_roadmap_card(1)
    assert coach.decide(1, aid, True) is True
    page2 = signed_in.get("/coach").text
    assert "Plan my next two weeks" in page2
    assert "Review my roadmap" in page2
    assert "Build my training roadmap" not in page2


def test_followup_plan_ignored_on_non_roadmap_card(signed_in, monkeypatch):
    tid = coach.new_plan_thread(1)
    now = platform.utc_now()
    proposal = {
        "kind": "intensity_mix",
        "summary": "Use pyramidal mix.",
        "reason": "Fits your riding.",
        "content": {"mix": "pyramidal"},
    }
    with platform.connect() as conn:
        mid = int(
            conn.execute(
                "INSERT INTO coach_messages (athlete_id, thread_id, role, kind, text, created_utc) "
                "VALUES (1, ?, 'coach', 'chat', 'Mix card.', ?)",
                (tid, now),
            ).lastrowid
        )
        aid = int(
            conn.execute(
                "INSERT INTO coach_actions (athlete_id, message_id, kind, proposal_json, status) "
                "VALUES (1, ?, 'intensity_mix', ?, 'open')",
                (mid, json.dumps(proposal)),
            ).lastrowid
        )
    called = []
    monkeypatch.setattr(coach, "chat", lambda *a, **kw: called.append((a, kw)))
    chat = signed_in.get(f"/coach?thread={tid}")
    resp = signed_in.post(
        f"/cards/{aid}",
        data={"csrf_token": _csrf(chat.text), "then": "plan", "back": f"/coach?thread={tid}"},
        follow_redirects=False,
    )
    assert resp.status_code == 303
    assert resp.headers["location"] == f"/coach?thread={tid}"
    assert called == []


def test_fri_sun_roadmap_summary_includes_week_after_next(signed_in):
    from datetime import date

    _, aid = _seed_roadmap_card(1)
    assert coach.decide(1, aid, True) is True
    wed_summary = coach.roadmap_summary(1, date(2026, 12, 16))
    assert wed_summary is not None and "week_after_next" not in wed_summary
    fri_summary = coach.roadmap_summary(1, date(2026, 12, 18))
    assert fri_summary is not None and fri_summary["week_after_next"]["week_start"] == "2026-12-28"
