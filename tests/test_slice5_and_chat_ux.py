"""Tests for v2.7.0: Slice 5 discipline modules, ongoing-constraint coach_profile cards, and button-choice replies."""

import json
import re
from datetime import date

import pytest

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _knowledge, _package, _schema, _store, api as coach
from cyclotron.coach.tests.test_coach import fake  # noqa: F401 - pytest fixture
from cyclotron.platform import api as platform
from cyclotron.web.tests.conftest import client, signed_in  # noqa: F401 - pytest fixtures

DAY = date(2026, 12, 18)


def _event_profile(event_type: str, event_name: str = "Target Event") -> dict:
    return {
        "goals_v2": {
            "maintenance": False,
            "goals": [
                {"kind": "event", "event_type": event_type, "event_name": event_name, "by": "2027-06-01", "main": True}
            ],
        }
    }


@pytest.mark.parametrize("discipline", ["gran_fondo", "race", "brevet", "multi_day"])
def test_discipline_modules_exclusive_and_archetype_keys_valid(discipline):
    others = {"gran_fondo", "race", "brevet", "multi_day"} - {discipline}
    prof = _event_profile(discipline)
    selected = _knowledge.select("plan", profile=prof)
    assert discipline in selected
    assert not (others & set(selected))
    assert "core" in _knowledge.select("flag", profile=prof)
    assert discipline not in _knowledge.select("flag", profile=prof)

    # Non-event goals must not load any discipline module
    maint = {"goals_v2": {"maintenance": True, "goals": []}}
    assert not ({"gran_fondo", "race", "brevet", "multi_day"} & set(_knowledge.select("plan", profile=maint)))

    # Monotonic thread caching must not lock an old discipline when Main Goal switches
    switched = _knowledge.select(
        "plan", profile=_event_profile(next(iter(others))), prior=[discipline, "planning_core"]
    )
    assert discipline not in switched

    # Every backticked archetype key in the module markdown must exist in ARCHETYPES
    md = _knowledge.read_module(discipline)
    tokens = set(re.findall(r"`([a-z0-9_]+)`", md))
    assert tokens
    unknown = tokens - set(calendar.ARCHETYPES)
    assert not unknown, f"{discipline}.md references unknown archetypes: {sorted(unknown)}"


def test_coach_profile_ongoing_constraint_preserves_mix_and_keeps_thread_active(fake, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-18T10:00:00Z")
    athletes.save_coach_profile(
        1,
        {"preferences": {"intensity_mix": "threshold", "notes": ""}},
        "onboarding",
        confirmed=True,
    )
    initial_cutoff = athletes.profile_start(1)
    assert initial_cutoff == "2026-12-18T10:00:00Z"

    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-18T12:00:00Z")
    card = _schema.Action(
        kind="coach_profile",
        summary="Save CAPOX 3-week chemo cycles to your coach notes",
        reason="Future conversations will plan around your infusion week automatically.",
        content=json.dumps({"preferences": {"notes": "CAPOX 6x 3-week cycles from 14 Dec; write off infusion week."}}),
    )
    fake.replies = [_schema.Reply(text="I can save that schedule to your notes.", figures=[], action=card)]
    tid = coach.chat(1, "I have 3-week CAPOX cycles starting 14 Dec.", kind="plan")
    action_id = coach.thread(1, thread_id=tid)["messages"][-1]["actions"][0]["id"]

    assert coach.decide(1, action_id, True) is True

    prof = athletes.coach_profile(1)
    assert prof is not None
    assert prof["source"] == "coach"
    assert prof["sections"]["preferences"]["intensity_mix"] == "threshold"
    assert "CAPOX 6x 3-week cycles" in prof["sections"]["preferences"]["notes"]
    assert athletes.profile_start(1) == initial_cutoff  # thread cutoff unchanged

    t = coach.thread(1, thread_id=tid)
    assert t is not None and not t["before_profile_start"]


def test_question_choices_validation(fake, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    pkg = {"plan": {"window": {"from": DAY.isoformat(), "to": "2026-12-27"}}}

    ok = _schema.Reply(
        text="Two quick questions.",
        figures=[],
        questions=["Write off infusion week?", "Any other days away?"],
        question_choices=[["Yes, write it off", "Easy spin only"], []],
    )
    assert _checks.reply(ok, pkg, set(), "chat", call_kind="plan") == []

    no_q = _schema.Reply(text="Hi", figures=[], question_choices=[["Yes", "No"]])
    assert _checks.reply(no_q, pkg, set(), "chat", call_kind="plan") == ["question_choices requires questions."]

    too_many_lists = _schema.Reply(
        text="One question.",
        figures=[],
        questions=["Ready?"],
        question_choices=[["Yes", "No"], ["Extra"]],
    )
    assert any(
        "more entries than questions" in p for p in _checks.reply(too_many_lists, pkg, set(), "chat", call_kind="plan")
    )

    too_many_opts = _schema.Reply(
        text="One question.",
        figures=[],
        questions=["Pick one?"],
        question_choices=[["A", "B", "C", "D", "E", "F"]],
    )
    assert any("too many choices" in p for p in _checks.reply(too_many_opts, pkg, set(), "chat", call_kind="plan"))

    bad_voice = _schema.Reply(
        text="One question.",
        figures=[],
        questions=["Which days?"],
        question_choices=[["Mon/Wed", "Your call"]],
    )
    assert any("your call" in p.lower() for p in _checks.reply(bad_voice, pkg, set(), "chat", call_kind="plan"))

    blank_choice = _schema.Reply(
        text="One question.",
        figures=[],
        questions=["Which days?"],
        question_choices=[["   "]],
    )
    assert any("cannot be blank" in p for p in _checks.reply(blank_choice, pkg, set(), "chat", call_kind="plan"))


def test_coach_profile_v1_migrates_safely_before_merging_preferences(fake, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-18T10:00:00Z")
    athletes.save_coach_profile(
        1,
        {
            "availability": {"days": ["Monday", "Wednesday"], "hours_per_week": 3.0},
            "training_preferences": {"intensity_mix": "polarised"},
            "goals": {"summary": "Finish strong"},
        },
        "onboarding",
        confirmed=True,
    )
    assert athletes.coach_profile(1)["schema_version"] == 1
    initial_cutoff = athletes.profile_start(1)

    monkeypatch.setattr(platform, "utc_now", lambda: "2026-12-18T12:00:00Z")
    card = _schema.Action(
        kind="coach_profile",
        summary="Save CAPOX schedule",
        reason="Keep treatment weeks visible across threads.",
        content=json.dumps({"preferences": {"notes": "CAPOX 3-week cycles"}}),
    )
    fake.replies = [_schema.Reply(text="Saved to profile notes.", figures=[], action=card)]
    tid = coach.chat(1, "Note my CAPOX schedule.", kind="plan")
    action_id = coach.thread(1, thread_id=tid)["messages"][-1]["actions"][0]["id"]
    assert coach.decide(1, action_id, True) is True

    prof = athletes.coach_profile(1)
    assert prof is not None and prof["schema_version"] == 2
    assert "Monday" in prof["sections"]["week"]["days"]
    assert prof["sections"]["preferences"]["intensity_mix"] == "polarised"
    assert prof["sections"]["preferences"]["notes"] == "CAPOX 3-week cycles"
    assert athletes.profile_start(1) == initial_cutoff


def test_coach_chat_renders_button_replies_for_open_questions(signed_in, fake, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    fake.replies = [
        _schema.Reply(
            text="A couple of quick answers before I rebuild your roadmap.",
            figures=[],
            questions=["Write off the whole infusion week?", "How long were your worst days?"],
            question_choices=[["Yes, write it off", "Keep easy spins"], []],
        ),
        _schema.Reply(text="Understood, keeping infusion week light.", figures=[]),
    ]

    tid = coach.new_plan_thread(1)
    coach.chat(1, "Plan around my 3-week cycles.", thread_id=tid)

    open_resp = signed_in.get(f"/coach?thread={tid}")
    assert open_resp.status_code == 200
    assert "data-question-reply" in open_resp.text
    assert 'class="q-reply-list"' in open_resp.text
    assert 'data-q-choice="Yes, write it off"' in open_resp.text
    assert 'data-q-choice="Keep easy spins"' in open_resp.text
    assert "data-q-other" in open_resp.text
    assert "data-q-open" in open_resp.text
    assert '<ol class="bubble-questions">' not in open_resp.text

    # Athlete sends composed answers; inline bubble-questions return on the answered message and form resets
    coach.chat(1, "1. Yes, write it off\n2. About 4 days", thread_id=tid)
    done_resp = signed_in.get(f"/coach?thread={tid}")
    assert done_resp.status_code == 200
    assert '<ol class="bubble-questions">' in done_resp.text
    assert "data-question-reply" not in done_resp.text
    assert _store.messages(1, tid)[1]["body"]["question_choices"] == [["Yes, write it off", "Keep easy spins"], []]
