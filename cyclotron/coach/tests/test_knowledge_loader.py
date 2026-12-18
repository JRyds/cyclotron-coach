"""Tests for Slice 2: 3-layer modular coaching knowledge loader and monotonic thread caching."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.coach import _checks, _knowledge, _package, _schema, _store, api
from cyclotron.coach.tests.test_coach import DAY, fake  # noqa: F401 - pytest fixtures


def test_layer2_selects_by_call_kind_and_active_planning():
    assert _knowledge.select("check") == ["core", "ride_note"]
    assert _knowledge.select("note") == ["core", "ride_note"]
    assert _knowledge.select("note", allow_plan=True) == ["core", "ride_note", "planning_core"]
    assert _knowledge.select("reply") == ["core", "ride_note"]
    assert _knowledge.select("plan") == ["core", "planning_core"]
    assert _knowledge.select("chat", allow_plan=True) == ["core", "planning_core"]
    assert _knowledge.select("chat", allow_plan=False) == ["core"]
    assert _knowledge.select("flag") == ["core", "flag_wording"]


def test_layer3_triggers_only_when_relevant():
    # Recovery & breaks triggers (real package["day"]["markers"] shape + ongoing/recent breaks)
    assert "recovery_and_breaks" in _knowledge.select("note", package={"day": {"markers": {"hrv": {"on": 1}}}})
    assert "recovery_and_breaks" not in _knowledge.select("note", package={"day": {"markers": {"hrv": {"on": 0}}}})
    assert "recovery_and_breaks" in _knowledge.select(
        "plan",
        day=date(2026, 5, 15),
        breaks=[{"start_date": "2026-05-01", "end_date": "2026-05-05"}],
    )
    assert "recovery_and_breaks" in _knowledge.select(
        "plan",
        day=date(2026, 5, 15),
        breaks=[{"start_date": "2026-05-10", "end_date": "2026-05-20"}],  # ongoing break
    )
    assert "recovery_and_breaks" not in _knowledge.select(
        "plan",
        day=date(2026, 5, 30),
        breaks=[{"start_date": "2026-05-01", "end_date": "2026-05-05"}],
    )
    assert "recovery_and_breaks" in _knowledge.select(
        "plan", profile={"away": {"ranges": [{"from_date": "2026-06-01"}]}}
    )
    assert "recovery_and_breaks" in _knowledge.select("chat", msgs=[{"text": "I feel very tired this week"}])

    # Tests & thresholds triggers
    assert "tests_and_thresholds" in _knowledge.select("plan", package={"plan": {"ftp_check": {"on": True}}})
    assert "tests_and_thresholds" in _knowledge.select("note", package={"log": {"set_out_to_do": "20-minute test"}})
    assert "tests_and_thresholds" in _knowledge.select("chat", msgs=[{"text": "Should I retest my FTP?"}])
    assert "tests_and_thresholds" not in _knowledge.select("note", package={"log": {"set_out_to_do": "Easy"}})

    # Strength & other sports triggers
    assert "strength_and_other_sports" in _knowledge.select(
        "plan", profile={"other_sessions": {"sessions": [{"activity": "strength"}]}}
    )
    assert "strength_and_other_sports" in _knowledge.select("note", package={"activity": {"sport": "running"}})
    assert "strength_and_other_sports" in _knowledge.select("chat", msgs=[{"text": "Can I lift weights tomorrow?"}])
    assert "strength_and_other_sports" not in _knowledge.select("note", package={"activity": {"sport": "cycling"}})


def test_monotonic_modules_across_multi_turn_thread(fake, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    fake.replies = [
        _schema.Reply(text="You can retest your FTP next week.", figures=[]),
        _schema.Reply(text="Sounds good, keep it steady.", figures=[]),
    ]
    tid = api.chat(1, "Should I retest my FTP?")
    first_sys = "\n".join(b["text"] for b in fake.sent[0]["system"])
    assert "### FTP, CP and max HR" in first_sys

    # Second turn doesn't mention FTP, yet tests_and_thresholds stays loaded monotonically
    api.chat(1, "Great, thanks!", thread_id=tid)
    second_sys = "\n".join(b["text"] for b in fake.sent[1]["system"])
    assert "### FTP, CP and max HR" in second_sys

    msgs = _store.messages(1, tid)
    coach_msgs = [m for m in msgs if m["role"] == "coach"]
    pkg = _store.package(1, coach_msgs[-1]["package_id"])
    assert "tests_and_thresholds" in pkg["sections"]["modules"]


def test_prompt_size_drops_substantially_vs_full_monolith():
    full_words = sum(len(_knowledge.read_module(m).split()) for m in _knowledge.ALL_MODULES)
    note_words = sum(len(b["text"].split()) for b in _package.system("note"))
    plan_words = sum(len(b["text"].split()) for b in _package.system("plan"))
    chat_words = sum(len(b["text"].split()) for b in _package.system("chat"))
    # Each call loads far less than the old full monolith (~4,800+ words)
    assert note_words < full_words * 0.65
    assert plan_words < full_words * 0.55
    assert chat_words < full_words * 0.30


def test_v2_profile_uses_v2_section_keys_in_system_prompt_and_checks(fake):  # noqa: F811
    athletes.save_coach_profile(
        1,
        {"week": {"days": {"Monday": 60}, "trainer": None, "trainer_other": "", "erg": None}},
        "onboarding",
        confirmed=True,
    )
    text = "\n".join(b["text"] for b in _package.system("chat", athlete_id=1))
    assert "goals_v2" in text and "other_sessions" in text
    assert _package.general_package(1, DAY)["sections"] == list(athletes.V2_SECTIONS)
    card = _schema.Action(
        kind="coach_profile",
        summary="Update injuries",
        reason="Athlete cleared knee pain.",
        content='{"injuries_v2": {"has_injury": false, "injuries": []}}',
    )
    assert _checks.action(card) == []
