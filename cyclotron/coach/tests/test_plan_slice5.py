"""Milestone 3 slice 5 tests: plan cards in Coach chat and ride notes, retries, superseding, tokens, E2."""

import json
from datetime import date

import pytest

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _client, _package, _schema, _store, api
from cyclotron.coach.tests.test_coach import DAY, fake, note, ride  # noqa: F401 - pytest fixtures
from cyclotron.coach.tests.test_plan_slice3 import MONDAY, WINDOW_END, _easy_workout, _good_plan_dict
from cyclotron.platform import api as platform

PLAN_MAX = _client.PLAN_REPLY_TOKENS + _client.THINKING_TOKENS
STD_MAX = _client.REPLY_TOKENS + _client.THINKING_TOKENS


def _plan_action(plan_dict: dict, summary: str = "Two easy weeks", reason: str = "Ride backed.") -> _schema.Action:
    return _schema.Action(kind="plan", summary=summary, reason=reason, content=json.dumps(plan_dict))


def _sent_package(call_kwargs: dict) -> dict:
    return json.loads(call_kwargs["messages"][0]["content"][1]["text"])["package"]


def _sent_conversation(call_kwargs: dict) -> list[dict]:
    return json.loads(call_kwargs["messages"][0]["content"][2]["text"])["conversation"]["messages"]


def _coach_calls(athlete_id: int) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute("SELECT * FROM coach_calls WHERE athlete_id = ? ORDER BY id", (athlete_id,)).fetchall()
    return [dict(r) for r in rows]


def test_chat_plan_card_in_general_and_plan_threads_and_coach_calls_row(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    wid = calendar.save_workout(1, None, _easy_workout("Seed"), MONDAY, source="athlete")
    calendar.schedule(1, wid, date(2026, 1, 6), MONDAY, source="athlete")
    base_id = calendar.latest_change_id(1)
    before_sessions = len(calendar.sessions(1, MONDAY, WINDOW_END, MONDAY))

    plan_card = _plan_action(_good_plan_dict(ride))
    fake.replies = [
        _schema.Reply(text="Here is next week.", figures=["plan.rides.0.load.tss"], action=plan_card),
        _schema.Reply(text="Plan thread reply.", figures=["plan.rides.0.load.tss"], action=plan_card),
    ]

    # General thread at suggestions level -> call kind 'chat', plan attached under "plan"
    tid_gen = api.chat(1, "plan next week")
    pkg_gen = _sent_package(fake.sent[0])
    assert pkg_gen["plan"]["rides"][0]["id"] == ride
    assert fake.sent[0]["max_tokens"] == PLAN_MAX
    assert fake.sent[0]["output_config"] == {"effort": "medium"}

    card = api.open_plan(1)
    assert card is not None and card["kind"] == "plan"
    assert card["proposal"]["base_change_id"] == base_id
    assert len(calendar.sessions(1, MONDAY, WINDOW_END, MONDAY)) == before_sessions  # untouched until Accept

    # Plan thread -> call kind 'plan', effort 'high', plan attached under "plan"
    tid_plan = api.chat(1, "plan next week", kind="plan")
    assert tid_plan != tid_gen
    assert _sent_package(fake.sent[1])["plan"]["rides"][0]["id"] == ride
    assert fake.sent[1]["max_tokens"] == PLAN_MAX
    assert fake.sent[1]["output_config"] == {"effort": "high"}

    calls = _coach_calls(1)
    assert [c["kind"] for c in calls] == ["chat", "plan"]
    plan_row = calls[1]
    assert plan_row["effort"] == "high"
    assert plan_row["input_tokens"] == 10 and plan_row["output_tokens"] == 5
    assert plan_row["cache_write_tokens"] == 100 and plan_row["cache_read_tokens"] == 0


def test_bad_plan_cards_retry_once_and_two_failures_save_nothing(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    good = _good_plan_dict(ride)

    # 1. Bad workout -> retried once with reason, second succeeds
    bad_workout = {**good, "workouts": {"w1": {**_easy_workout(), "intent": "bogus_intent"}}}
    fake.replies = [
        _schema.Reply(text="Try 1", figures=[], action=_plan_action(bad_workout)),
        _schema.Reply(text="Fixed", figures=["plan.rides.0.load.tss"], action=_plan_action(good)),
    ]
    api.chat(1, "plan next week", kind="plan")
    assert len(fake.sent) == 2
    assert "refused your last reply" in fake.sent[1]["messages"][-1]["content"][-1]["text"]
    assert api.open_plan(1) is not None

    # 2. Missing basis figure -> fails twice -> CoachError, nothing new saved
    no_basis = {
        **good,
        "weeks": [{**good["weeks"][0], "figures": []}],
        "changes": [{"kind": "add", "date": "2026-01-07", "workout": "w1"}],
    }
    before_actions = len(_store.actions(1))
    fake.replies = [
        _schema.Reply(text="Bad 1", figures=[], action=_plan_action(no_basis)),
        _schema.Reply(text="Bad 2", figures=[], action=_plan_action(no_basis)),
    ]
    with pytest.raises(api.CoachError, match="failed the app's checks twice"):
        api.chat(1, "plan again", kind="plan")
    assert len(_store.actions(1)) == before_actions

    # 3. Stale/unknown session id -> fails twice -> nothing saved
    bad_session = {
        **good,
        "workouts": {},
        "changes": [{"kind": "remove", "session_id": 99999}],
    }
    fake.replies = [
        _schema.Reply(text="Bad 1", figures=[], action=_plan_action(bad_session)),
        _schema.Reply(text="Bad 2", figures=[], action=_plan_action(bad_session)),
    ]
    with pytest.raises(api.CoachError, match="99999"):
        api.chat(1, "remove old", kind="plan")
    assert len(_store.actions(1)) == before_actions


def test_second_plan_supersedes_first_and_declined_card_visible_next_call(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    good = _good_plan_dict(ride)
    fake.replies = [
        _schema.Reply(text="First plan.", figures=[], action=_plan_action(good, summary="Plan 1")),
        _schema.Reply(text="Revised plan.", figures=[], action=_plan_action(good, summary="Plan 2")),
        _schema.Reply(text="Understood.", figures=[]),
    ]
    tid = api.chat(1, "plan next week", kind="plan")
    a1 = api.open_plan(1)["id"]
    api.chat(1, "adjust Thursday", thread_id=tid)
    a2 = api.open_plan(1)["id"]
    assert a2 != a1
    statuses = {a["id"]: a["status"] for a in _store.actions(1)}
    assert statuses[a1] == "superseded" and statuses[a2] == "open"

    assert api.decide(1, a2, accept=False) is True
    api.chat(1, "No thanks", thread_id=tid)
    conv = _sent_conversation(fake.sent[2])
    cards = [m["card"] for m in conv if "card" in m]
    assert cards == [
        {"kind": "plan", "summary": "Plan 1", "status": "superseded"},
        {"kind": "plan", "summary": "Plan 2", "status": "declined"},
    ]


def test_ride_note_plan_card_at_suggestions_and_byte_identical_package_at_other_levels(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    activities.set_input(1, ride, label="unstructured")
    good = _good_plan_dict(ride)

    # At suggestions level (default), start() direct note and answer() note attach package["plan"] and allow 6000 tokens
    fake.replies = [
        _schema.Check(note=note(action=_plan_action(good, summary="Post-ride plan"))),
    ]
    assert api.start(1, ride) == "note"
    assert _sent_package(fake.sent[0])["plan"]["rides"][0]["id"] == ride
    assert fake.sent[0]["max_tokens"] == PLAN_MAX
    card = api.open_plan(1)
    assert card is not None and card["proposal"]["summary"] == "Post-ride plan"

    # At questions and reviews only levels, package sent is byte-identical to activity_package without "plan" and 3000 tokens
    item = activities.get(1, ride)
    for level in ("questions", "reviews only"):
        athletes.set_coach_settings(1, {"input_level": level})
        expected_pkg_text = _package.render("package", _package.activity_package(1, item))
        fake.sent.clear()
        fake.replies = [note()]
        api.answer(1, ride, {})
        assert fake.sent[0]["messages"][0]["content"][1]["text"] == expected_pkg_text
        assert "plan" not in _sent_package(fake.sent[0])
        assert fake.sent[0]["max_tokens"] == STD_MAX


def test_plan_part_and_6000_tokens_only_at_suggestions_and_in_plan_threads(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    athletes.set_coach_settings(1, {"input_level": "reviews only"})
    expected_gen_text = _package.render("package", _package.general_package(1, DAY))

    fake.replies = [
        _schema.Reply(text="Plain chat.", figures=[]),
        _schema.Reply(text="Plan chat.", figures=[]),
    ]
    api.chat(1, "plan next week")  # general thread at reviews -> no plan part, 3000 tokens
    api.chat(1, "plan next week", kind="plan")  # plan thread at reviews -> has plan part, 6000 tokens, call kind plan

    assert fake.sent[0]["messages"][0]["content"][1]["text"] == expected_gen_text
    assert "plan" not in _sent_package(fake.sent[0])
    assert fake.sent[0]["max_tokens"] == STD_MAX

    assert "plan" in _sent_package(fake.sent[1])
    assert fake.sent[1]["max_tokens"] == PLAN_MAX
    assert fake.sent[1]["output_config"] == {"effort": "high"}


def test_dated_test_card_catches_calendar_stale(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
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
    card = _schema.Action(
        kind="test",
        summary="20-min FTP test",
        reason="Signs say retest.",
        content=json.dumps(
            {"test": "20min", "how": "Warm up, 20 min all out.", "date": "2026-01-08", "workout": test_workout}
        ),
    )
    fake.replies = [_schema.Reply(text="Let's test.", figures=[], action=card)]
    tid = api.chat(1, "Should I test?")
    aid = api.thread(1, thread_id=tid)["messages"][1]["actions"][0]["id"]

    def _raise_stale(*args, **kwargs):
        raise calendar.Stale("Your calendar changed since the coach wrote this. Ask the coach again.")

    monkeypatch.setattr(calendar, "accept", _raise_stale)
    with pytest.raises(api.CoachError, match="Your calendar changed since the coach wrote this"):
        api.decide(1, aid, accept=True)

    assert {a["id"]: a["status"] for a in _store.actions(1)}[aid] == "superseded"
    assert calendar.sessions(1, MONDAY, WINDOW_END, MONDAY) == []
