"""Milestone 3 slice 2: store supersede, conversation card status, PLAN_ON guard, and plan effort."""

import json
from datetime import date

import pytest

from cyclotron.athletes import api as athletes
from cyclotron.coach import _checks, _client, _package, _schema, _store, api
from cyclotron.coach.tests.test_coach import Fake

DAY = date(2026, 1, 5)


@pytest.fixture
def fake(monkeypatch):
    from cyclotron.settings import api as settings

    f = Fake()
    monkeypatch.setattr(_client, "client", lambda key: f)
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    settings.set("anthropic_key", "sk-test")
    athletes.save_profile(1, name="One", time_zone="Europe/Madrid", sex="male")
    athletes.save_profile(2, name="Two", time_zone="Europe/Madrid", sex="female")
    return f


def _seed_action(athlete_id: int, kind: str, summary: str) -> tuple[int, int]:
    tid = _store.new_thread(athlete_id, "general")
    mid = _store.add_message(athlete_id, tid, "coach", "chat", f"Proposal: {summary}")
    aid = _store.add_action(athlete_id, mid, kind, {"kind": kind, "summary": summary, "content": {}, "reason": "r"})
    return tid, aid


def test_decide_superseded_and_supersede_open_isolates_athletes_and_kinds(fake):
    _, a1_plan_1 = _seed_action(1, "plan", "Week 1")
    _, a1_plan_2 = _seed_action(1, "plan", "Week 1 revised")
    _, a1_test = _seed_action(1, "test", "20-min test")
    _, a2_plan = _seed_action(2, "plan", "Athlete 2 week")

    assert _store.decide(1, a1_plan_1, "superseded") is True
    assert _store.decide(1, a1_plan_1, "accepted") is False  # already closed
    assert [a["id"] for a in _store.open_actions(1, "plan")] == [a1_plan_2]
    assert [a["id"] for a in _store.open_actions(2, "plan")] == [a2_plan]

    closed = _store.supersede_open(1, "plan")
    assert closed == 1
    assert _store.open_actions(1, "plan") == []
    assert [a["id"] for a in _store.open_actions(1, "test")] == [a1_test]  # other kind untouched
    assert [a["id"] for a in _store.open_actions(2, "plan")] == [a2_plan]  # other athlete untouched

    with pytest.raises(ValueError, match="Unknown action status"):
        _store.decide(1, a1_test, "bogus")


def test_conversation_tells_coach_card_status_and_leaves_plain_messages_unchanged(fake):
    card1 = _schema.Action(kind="intensity_mix", summary="Use pyramidal", reason="Fits", content='{"mix": "pyramidal"}')
    card2 = _schema.Action(
        kind="test", summary="20-min test", reason="Check FTP", content='{"test": "20m", "how": "all out"}'
    )
    fake.replies = [
        _schema.Reply(text="Try pyramidal.", figures=["day"], action=card1),
        _schema.Reply(text="Okay, no change.", figures=["day"]),
        _schema.Reply(text="Consider a test.", figures=["day"], action=card2),
        _schema.Reply(text="Got it.", figures=["day"]),
    ]

    tid = api.chat(1, "Which mix?")
    # Decline the first card.
    t = api.thread(1, thread_id=tid)
    aid1 = t["messages"][1]["actions"][0]["id"]
    assert api.decide(1, aid1, accept=False)

    # Next turn: coach sees card1 as declined; plain messages have no 'card' key.
    api.chat(1, "No thanks", thread_id=tid)
    conv_after_decline = json.loads(fake.sent[1]["messages"][0]["content"][2]["text"])["conversation"]["messages"]
    assert "card" not in conv_after_decline[0]  # athlete message
    assert conv_after_decline[1]["card"] == {"kind": "intensity_mix", "summary": "Use pyramidal", "status": "declined"}

    # Next turn: coach proposes card2 (open), and previous plain coach message has no 'card' key.
    api.chat(1, "Should I test?", thread_id=tid)
    conv_with_plain = json.loads(fake.sent[2]["messages"][0]["content"][2]["text"])["conversation"]["messages"]
    assert "card" not in conv_with_plain[3]  # plain coach reply has no card key

    # Next turn before deciding: coach sees card2 as open.
    t = api.thread(1, thread_id=tid)
    aid2 = t["messages"][5]["actions"][0]["id"]
    fake.replies = [_schema.Reply(text="Still open.", figures=["day"])]
    api.chat(1, "Thinking about it", thread_id=tid)
    conv_open = json.loads(fake.sent[3]["messages"][0]["content"][2]["text"])["conversation"]["messages"]
    assert conv_open[5]["card"] == {"kind": "test", "summary": "20-min test", "status": "open"}

    # Accept card2 and check next turn sees accepted.
    assert api.decide(1, aid2, accept=True)
    fake.replies = [_schema.Reply(text="Great.", figures=["day"])]
    api.chat(1, "Accepted!", thread_id=tid)
    conv_accepted = json.loads(fake.sent[4]["messages"][0]["content"][2]["text"])["conversation"]["messages"]
    assert conv_accepted[5]["card"] == {"kind": "test", "summary": "20-min test", "status": "accepted"}

    # Cached blocks (0 and 1) stay byte-for-byte identical across turns on the same day.
    assert fake.sent[1]["messages"][0]["content"][:2] == fake.sent[4]["messages"][0]["content"][:2]


def test_plan_action_refused_while_plan_on_is_false_and_retried(fake, monkeypatch):
    assert _checks.PLAN_ON is True
    monkeypatch.setattr(_checks, "PLAN_ON", False)
    plan_card = _schema.Action(kind="plan", summary="Next week", reason="Basis", content='{"weeks": []}')
    fake.replies = [
        _schema.Reply(text="Here is a plan.", figures=["day"], action=plan_card),
        _schema.Reply(text="Talked through without a card.", figures=["day"]),
    ]
    tid = api.chat(1, "Plan next week")
    assert len(fake.sent) == 2
    retry_note = fake.sent[1]["messages"][-1]["content"][-1]["text"]
    assert "plan cards are not switched on yet" in retry_note
    t = api.thread(1, thread_id=tid)
    assert all(m["actions"] == [] for m in t["messages"])


def test_plan_effort_is_high():
    assert _client.EFFORTS["plan"] == "high"
    assert _client.effort("plan") == "high"
