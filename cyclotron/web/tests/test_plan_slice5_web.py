"""Web tests for M3 slice 5 fixes: E1 stale plan card Decline button, E2 dated test card Stale handling."""

import re
from datetime import date, datetime

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import api as coach
from tools import seed_plan_card


def _today(athlete_id: int = 1) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _csrf(html: str) -> str:
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert m
    return m.group(1)


def _action_status(athlete_id: int, thread_id: int, action_id: int) -> str:
    t = coach.thread(athlete_id, thread_id=thread_id)
    assert t is not None
    for m in t["messages"]:
        for a in m.get("actions") or []:
            if a["id"] == action_id:
                return a["status"]
    raise AssertionError(f"Action {action_id} not found")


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


def test_stale_plan_card_offers_decline_and_fresh_card_offers_both(signed_in):
    today = _today(1)
    _, win_end = calendar.window(today)
    thread_id, action_id = seed_plan_card.seed(1)

    # Fresh card shows both Accept and Decline
    cal_fresh = signed_in.get("/calendar")
    assert cal_fresh.status_code == 200
    assert "The coach proposed a plan" in cal_fresh.text
    assert ">Accept<" in cal_fresh.text and ">Decline<" in cal_fresh.text

    # Change the calendar so the card becomes stale
    wid = calendar.save_workout(1, None, _easy_workout("Rider Added"), today, source="athlete")
    calendar.schedule(1, wid, today, today, source="athlete")
    before_count = len(calendar.sessions(1, today, win_end, today))

    cal_stale = signed_in.get("/calendar")
    assert cal_stale.status_code == 200
    assert "Your calendar changed since the coach wrote this. Ask the coach again." in cal_stale.text
    assert ">Accept<" not in cal_stale.text
    assert ">Decline<" in cal_stale.text

    # Posting Decline closes the stale card as declined, removes the band, leaves Calendar unchanged
    declined = signed_in.post(
        f"/cards/{action_id}",
        data={"csrf_token": _csrf(cal_stale.text), "accept": "0", "back": "/calendar"},
        follow_redirects=True,
    )
    assert declined.status_code == 200
    assert "Declined." in declined.text
    assert "The coach proposed a plan" not in declined.text
    assert _action_status(1, thread_id, action_id) == "declined"
    assert len(calendar.sessions(1, today, win_end, today)) == before_count


def test_dated_test_card_stale_shows_plain_message_and_supersedes(signed_in, monkeypatch):
    today = _today(1)
    _, win_end = calendar.window(today)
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
    proposal = {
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
    tid, aid = seed_plan_card.seed_action(1, "test", proposal, "Time for a test.")
    chat = signed_in.get(f"/coach?thread={tid}")

    def _raise_stale(*args, **kwargs):
        raise calendar.Stale("Your calendar changed since the coach wrote this. Ask the coach again.")

    monkeypatch.setattr(calendar, "accept", _raise_stale)
    resp = signed_in.post(
        f"/cards/{aid}",
        data={"csrf_token": _csrf(chat.text), "accept": "1", "back": f"/coach?thread={tid}"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Your calendar changed since the coach wrote this. Ask the coach again." in resp.text
    assert _action_status(1, tid, aid) == "superseded"
    assert calendar.sessions(1, today, win_end, today) == []
