"""Web end-to-end tests for M3 slice 4: plan card in Coach chat & Calendar band, Accept/Decline, stale, test cards."""

import json
import re
from datetime import date, datetime, timedelta

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import api as coach
from cyclotron.platform import api as platform
from cyclotron.web.tests.conftest import post
from tools import seed_plan_card


def _action_status(action_id: int) -> str:
    with platform.connect() as conn:
        row = conn.execute("SELECT status FROM coach_actions WHERE id = ?", (action_id,)).fetchone()
    assert row is not None
    return row["status"]


def _insert_action(athlete_id: int, thread_id: int, kind: str, proposal: dict, text: str = "Card.") -> int:
    with platform.connect() as conn:
        mid = conn.execute(
            "INSERT INTO coach_messages (thread_id, athlete_id, role, kind, text, created_utc) "
            "VALUES (?, ?, 'coach', 'chat', ?, ?)",
            (thread_id, athlete_id, text, platform.utc_now()),
        ).lastrowid
        return conn.execute(
            "INSERT INTO coach_actions (athlete_id, message_id, kind, proposal_json) VALUES (?, ?, ?, ?)",
            (athlete_id, mid, kind, json.dumps(proposal)),
        ).lastrowid


def _new_thread(athlete_id: int, kind: str = "general") -> int:
    with platform.connect() as conn:
        return conn.execute(
            "INSERT INTO coach_threads (athlete_id, kind, created_utc) VALUES (?, ?, ?)",
            (athlete_id, kind, platform.utc_now()),
        ).lastrowid


def _today(athlete_id: int = 1) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m
    return m.group(1)


def _easy_workout(name: str = "Easy Spin") -> dict:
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


def test_calendar_band_and_accept_from_calendar_adds_sessions_and_flashes(signed_in):
    # No band when there is no open plan card
    cal0 = signed_in.get("/calendar")
    assert cal0.status_code == 200
    assert "The coach proposed a plan" not in cal0.text

    # Seed two-week plan card (3 adds, 1 own-session move, 1 remove)
    thread_id, action_id = seed_plan_card.seed(1)
    assert coach.open_plan(1)["id"] == action_id

    # Calendar band appears with all three lists, step charts, own-session reason, and Accept/Decline
    cal = signed_in.get("/calendar")
    assert cal.status_code == 200
    assert "The coach proposed a plan" in cal.text
    assert "Added" in cal.text and "Moved or changed" in cal.text and "Removed" in cal.text
    assert "Easy Aerobic Spin" in cal.text and "Steady Tempo 2x12" in cal.text and "VO2 Max 4x3" in cal.text
    assert "step-chart-bars" in cal.text
    assert "your own session" in cal.text
    assert "keep a recovery day" in cal.text
    assert f"/cards/{action_id}" in cal.text
    assert ">Accept<" in cal.text and ">Decline<" in cal.text

    # Coach chat shows the same card
    chat = signed_in.get(f"/coach?thread={thread_id}")
    assert chat.status_code == 200
    assert "Two-week aerobic and VO2 build" in chat.text
    assert "step-chart-bars" in chat.text

    # Accept from Calendar: adds sessions, flashes count, band disappears
    csrf = _csrf(cal.text)
    resp = signed_in.post(
        f"/cards/{action_id}",
        data={"csrf_token": csrf, "accept": "1", "back": "/calendar"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Plan accepted: 3 sessions added." in resp.text
    assert "The coach proposed a plan" not in resp.text

    today = _today(1)
    _, win_end = calendar.window(today)
    sessions = calendar.sessions(1, today, win_end, today)
    assert len(sessions) == 4  # 3 added + 1 moved (1 removed)
    changes = [c for c in calendar.changes(1) if c["via"] == "coach_card" and c["coach_action_id"] == action_id]
    assert len(changes) == 5
    assert _action_status(action_id) == "accepted"

    # Second Accept of the same card applies nothing twice
    signed_in.post(
        f"/cards/{action_id}",
        data={"csrf_token": _csrf(resp.text), "accept": "1", "back": "/calendar"},
        follow_redirects=True,
    )
    assert len(calendar.sessions(1, today, win_end, today)) == 4


def test_decline_stale_and_unapplicable_plan_cards(signed_in):
    # Decline leaves calendar untouched and closes card
    _, a1 = seed_plan_card.seed(1)
    today = _today(1)
    _, win_end = calendar.window(today)
    before = len(calendar.sessions(1, today, win_end, today))

    cal = signed_in.get("/calendar")
    resp = signed_in.post(
        f"/cards/{a1}",
        data={"csrf_token": _csrf(cal.text), "accept": "0", "back": "/calendar"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Declined." in resp.text
    assert "The coach proposed a plan" not in resp.text
    assert len(calendar.sessions(1, today, win_end, today)) == before
    assert _action_status(a1) == "declined"

    # Stale: change calendar after card is stored -> Calendar band shows stale notice & no buttons; POST flashes stale
    thread_id, a2 = seed_plan_card.seed(1)
    wid = calendar.save_workout(1, None, _easy_workout("Extra Ride"), today, source="athlete")
    calendar.schedule(1, wid, today, today, source="athlete")

    chat_stale = signed_in.get(f"/coach?thread={thread_id}")
    assert "Your calendar changed since the coach wrote this. Ask the coach again." in chat_stale.text
    assert ">Accept<" not in chat_stale.text and ">Decline<" not in chat_stale.text

    resp_stale = signed_in.post(
        f"/cards/{a2}",
        data={"csrf_token": _csrf(chat_stale.text), "accept": "1", "back": f"/coach?thread={thread_id}"},
        follow_redirects=True,
    )
    assert "Your calendar changed since the coach wrote this. Ask the coach again." in resp_stale.text
    assert _action_status(a2) == "superseded"

    # Unapplicable (preview problems, not stale): e.g. plan window in the past -> no Accept button
    past = today - timedelta(days=5)
    past_monday = past - timedelta(days=past.weekday())
    bad_proposal = {
        "summary": "Old plan",
        "reason": "Expired.",
        "content": {
            "plan": {
                "window_from": past.isoformat(),
                "window_to": (past + timedelta(days=2)).isoformat(),
                "workouts": {"A": _easy_workout("Old Spin")},
                "changes": [{"kind": "add", "date": past.isoformat(), "workout": "A"}],
                "own_sessions": [],
            },
            "weeks": [
                {
                    "start": past_monday.isoformat(),
                    "reason": "Old week.",
                    "basis": {"typical_week": True},
                    "figures": [],
                }
            ],
        },
        "base_change_id": calendar.latest_change_id(1),
    }
    _insert_action(1, thread_id, "plan", bad_proposal, "Old plan")
    chat_bad = signed_in.get(f"/coach?thread={thread_id}")
    assert "This plan can no longer be applied:" in chat_bad.text
    assert ">Accept<" not in chat_bad.text


def test_dated_and_undated_test_cards_via_web(signed_in):
    today = _today(1)
    tid = _new_thread(1, "general")
    test_workout = {
        "name": "20-Min FTP Test",
        "intent": "test_20min",
        "items": [
            {
                "item": "step",
                "type": "active",
                "duration_kind": "time",
                "duration_s": 1200,
                "target": {"kind": "open"},
            }
        ],
    }
    dated_proposal = {
        "kind": "test",
        "summary": "20-min FTP test",
        "reason": "Signs point to higher FTP.",
        "content": {
            "test": "20min",
            "how": "Warm up, then 20 min.",
            "date": today.isoformat(),
            "workout": test_workout,
        },
    }
    a_dated = _insert_action(1, tid, "test", dated_proposal, "Time for a test.")

    undated_proposal = {
        "kind": "test",
        "summary": "Manual ramp test",
        "reason": "Copy by hand.",
        "content": {"test": "ramp", "how": "Increase power every minute."},
    }
    a_undated = _insert_action(1, tid, "test", undated_proposal, "Manual test.")

    chat = signed_in.get(f"/coach?thread={tid}")
    csrf = _csrf(chat.text)
    signed_in.post(f"/cards/{a_dated}", data={"csrf_token": csrf, "accept": "1", "back": f"/coach?thread={tid}"})
    sessions = calendar.sessions(1, today, today, today)
    assert len(sessions) == 1 and sessions[0].name == "20-Min FTP Test" and sessions[0].source == "coach"

    signed_in.post(f"/cards/{a_undated}", data={"csrf_token": csrf, "accept": "1", "back": f"/coach?thread={tid}"})
    assert len(calendar.sessions(1, today, today, today)) == 1


def test_other_athlete_cannot_see_or_accept_plan_card(signed_in):
    _, a1 = seed_plan_card.seed(1)
    # Log out athlete 1 and sign up athlete 2
    post(signed_in, "/logout", {}, "/calendar")
    post(
        signed_in,
        "/signup",
        {"username": "bob", "password": "a long password 2", "again": "a long password 2"},
        "/signup",
    )
    post(
        signed_in,
        "/setup",
        {
            "name": "Bob",
            "time_zone": "Europe/Berlin",
            "sex": "male",
            "birth_date": "1985-05-01",
            "weight": "78",
            "ftp": "240",
            "max_hr": "182",
            "garmin_key": "garmin-key-2",
            "power_meter": "1",
        },
        "/setup",
    )

    cal2 = signed_in.get("/calendar")
    assert "The coach proposed a plan" not in cal2.text

    # Athlete 2 posting to athlete 1's card id does nothing
    signed_in.post(
        f"/cards/{a1}",
        data={"csrf_token": _csrf(cal2.text), "accept": "1", "back": "/calendar"},
        follow_redirects=True,
    )
    assert _action_status(a1) == "open"
    assert coach.open_plan(2) is None
