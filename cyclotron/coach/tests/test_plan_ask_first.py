"""Tests for Part A: ask-first planning questions, refusal with action, plan-only scope, voice check, and two-turn flow."""

import json

import pytest
from pydantic import ValidationError

from cyclotron.athletes import api as athletes
from cyclotron.coach import _package, _schema, _store, api
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures


def _plan_action(ride_id: int) -> _schema.Action:
    plan = {
        "window": {"from": DAY.isoformat(), "to": "2026-01-18"},
        "weeks": [
            {
                "start": "2026-01-05",
                "reason": "Steady base week.",
                "basis": {"ride": ride_id},
                "figures": ["plan.rides.0.load.tss"],
            }
        ],
        "workouts": {
            "w1": {
                "name": "Easy Spin",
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
        "changes": [{"kind": "add", "date": "2026-01-07", "workout": "w1"}],
        "own_sessions": [],
    }
    return _schema.Action(kind="plan", summary="Next week", reason="Easy base.", content=json.dumps(plan))


def test_reply_questions_schema_limits():
    r = _schema.Reply(text="A couple of quick questions.", questions=["Which days do you lift?"])
    assert r.questions == ["Which days do you lift?"]
    with pytest.raises(ValidationError):
        _schema.Reply(text="Hi", questions=[""])
    with pytest.raises(ValidationError):
        _schema.Reply(text="Hi", questions=["x" * 301])
    with pytest.raises(ValidationError):
        _schema.Reply(text="Hi", questions=["Q?"] * (_schema.MAX_QUESTIONS + 1))


def test_plan_questions_accepted_and_stored(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    questions = ["Which days do you lift this week?", "How do your legs feel today?"]
    fake.replies = [
        _schema.Reply(text="Before I write the plan, two quick questions.", figures=[], questions=questions)
    ]

    tid = api.chat(1, "Plan my week please", kind="plan")
    msgs = _store.messages(1, tid)
    coach_msg = next(m for m in msgs if m["role"] == "coach")
    assert coach_msg["body"]["questions"] == questions
    assert coach_msg["actions"] == []


def test_questions_and_plan_action_together_refused_twice_then_error(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    bad = _schema.Reply(
        text="Here is a plan and a question.",
        figures=["plan.rides.0.load.tss"],
        questions=["Which days do you lift?"],
        action=_plan_action(ride),
    )
    fake.replies = [bad, bad]
    tid = api.new_plan_thread(1)

    with pytest.raises(api.CoachError) as exc_info:
        api.chat(1, "Plan my week", thread_id=tid)

    assert len(fake.sent) == 2
    assert "Ask your questions first, or send the plan, not both." in str(exc_info.value)
    assert _store.messages(1, tid) == []
    assert _store.open_actions(1, "plan") == []


def test_plan_thread_questions_first_then_answer_then_plan_card(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    questions = ["Which days do you lift?", "Any other activities planned?"]
    fake.replies = [
        _schema.Reply(text="Two quick questions before I draw the plan.", figures=[], questions=questions),
        _schema.Reply(
            text="Here is your week around Tuesday strength.",
            figures=["plan.rides.0.load.tss"],
            action=_plan_action(ride),
        ),
    ]

    tid = api.new_plan_thread(1)
    api.chat(1, "Plan next week", thread_id=tid)
    api.chat(1, "I lift Tuesday and walk daily.", thread_id=tid)

    assert len(fake.sent) == 2
    # Second call receives the stored questions in the conversation history
    conv_block = fake.sent[1]["messages"][0]["content"][-1]["text"]
    assert "Which days do you lift?" in conv_block
    msgs = _store.messages(1, tid)
    coach_msgs = [m for m in msgs if m["role"] == "coach"]
    assert len(coach_msgs) == 2
    assert coach_msgs[0]["body"]["questions"] == questions
    assert coach_msgs[0]["actions"] == []
    assert coach_msgs[1]["body"]["questions"] == []
    assert len(coach_msgs[1]["actions"]) == 1
    assert coach_msgs[1]["actions"][0]["kind"] == "plan"


def test_questions_refused_without_plan_part(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    bad = _schema.Reply(text="Quick question.", figures=[], questions=["Which days do you lift?"])
    # General chat below the suggestions level: no plan part, so no questions
    athletes.set_coach_settings(1, {"input_level": "questions"})
    fake.replies = [bad, bad]
    with pytest.raises(api.CoachError, match="Questions belong only in a chat with a `plan` part."):
        api.chat(1, "How is my fitness?", kind="general")
    assert len(fake.sent) == 2

    # Activity reply
    fake.sent.clear()
    fake.replies = [bad, bad]
    with pytest.raises(api.CoachError, match="Questions belong only in a chat with a `plan` part."):
        api.reply(1, ride, "How did that ride look?")
    assert len(fake.sent) == 2


def test_questions_accepted_in_general_chat_at_suggestions_level(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    athletes.set_coach_settings(1, {"input_level": "suggestions"})
    questions = ["Which days do you lift?"]
    fake.replies = [_schema.Reply(text="Before I plan, one question.", figures=[], questions=questions)]
    tid = api.chat(1, "Plan my week", kind="general")
    assert len(fake.sent) == 1
    coach_msgs = [m for m in _store.messages(1, tid) if m["role"] == "coach"]
    assert coach_msgs[0]["body"]["questions"] == questions


def test_questions_checked_by_voice_check(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    bad = _schema.Reply(
        text="Before I plan:",
        figures=[],
        questions=["Do you want w1 on Tuesday? You decide."],
    )
    fake.replies = [bad, bad]
    with pytest.raises(api.CoachError) as exc_info:
        api.chat(1, "Plan my week", kind="plan")
    msg = str(exc_info.value)
    assert "question 1" in msg
    assert "you decide" in msg.lower()
