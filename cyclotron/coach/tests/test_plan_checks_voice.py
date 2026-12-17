"""Tests for Part C: voice check, workout key format, 200-word cap, plan size cap, hard-session cap, retry/error."""

import json
from datetime import date

import pytest

from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _package, _plan_checks, _plan_part, _schema, api
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures

MONDAY = date(2026, 1, 5)


def _step(duration_s: int = 1800, low: int = 55, high: int = 65) -> dict:
    return {
        "item": "step",
        "type": "active",
        "duration_kind": "time",
        "duration_s": duration_s,
        "target": {"kind": "power_pct_ftp", "low_pct": low, "high_pct": high},
    }


def _workout(
    name: str = "Easy Spin", duration_s: int = 1800, intent: str = "easy", low: int = 55, high: int = 65
) -> dict:
    return {"name": name, "intent": intent, "items": [_step(duration_s, low, high)]}


def _plan(
    ride_id: int, *, workouts: dict | None = None, changes: list | None = None, reason: str = "Steady week."
) -> dict:
    return {
        "window": {"from": "2026-01-05", "to": "2026-01-18"},
        "weeks": [
            {
                "start": "2026-01-05",
                "reason": reason,
                "basis": {"ride": ride_id},
                "figures": ["plan.rides.0.load.tss"],
            }
        ],
        "workouts": workouts if workouts is not None else {"w1": _workout()},
        "changes": changes if changes is not None else [{"kind": "add", "date": "2026-01-07", "workout": "w1"}],
        "own_sessions": [],
    }


def test_voice_check_refuses_paths_phrases_and_keys_and_accepts_clean():
    known = {"day.usual_load", "morning.days.0.resting_hr"}
    assert _checks.voice_problems("the reply", "Resting HR has been steady this week.", known) == []

    # (a) figure path
    probs_path = _checks.voice_problems("the reply", "Load is above (day.usual_load) today.", known)
    assert len(probs_path) == 1 and "day.usual_load" in probs_path[0] and "the reply" in probs_path[0]

    # (b) forbidden phrases, case-insensitive
    for phrase in (
        "You decide",
        "UP TO YOU",
        "your call",
        "Published rules",
        "Our way of working",
        "my way of working",
    ):
        probs = _checks.voice_problems("the reply", f"Here is the plan — {phrase}.", known)
        assert len(probs) == 1, f"expected refusal for {phrase!r}"

    # (c) workout key token
    probs_key = _checks.voice_problems("the reply", "Ride w1 on Wednesday and w12 on Friday.", known)
    assert len(probs_key) == 1 and "w1" in probs_key[0] and "w12" in probs_key[0]


def test_voice_check_runs_on_note_card_and_week_reason(ride):  # noqa: F811
    package = {
        "activity": {"form": "full"},
        "rules": {"max_sections": 2, "input_level": "suggestions", "tables": []},
        "plan": _plan_part.plan_part(1, MONDAY),
    }
    known = _checks.paths(package) | {"day.usual_load"}
    bad_note = _schema.Note(
        headline="Check day.usual_load",
        opening="You decide what to do.",
        summary="Workout w1 went well.",
        sections=[
            _schema.Section(
                title="Published load", group="load", body="Our way of working.", figures=["day.usual_load"]
            )
        ],
        conditions="Up to you.",
        looking_ahead="Your call next.",
    )
    probs = _checks.note(bad_note, package, known, 1, MONDAY)
    assert len(probs) >= 7

    bad_week_plan = _plan(ride, reason="Built from day.usual_load so you decide on w1.")
    _, wprobs = _plan_checks.check_plan(1, bad_week_plan, package, known, MONDAY)
    assert any("day.usual_load" in p for p in wprobs)
    assert any("you decide" in p for p in wprobs)
    assert any("w1" in p for p in wprobs)


def test_workout_key_format_and_200_word_plan_reply_cap(ride):  # noqa: F811
    package = {"plan": _plan_part.plan_part(1, MONDAY)}
    known = _checks.paths(package)

    for bad_key in ("A", "w0", "w100", "workout1"):
        p = _plan(
            ride, workouts={bad_key: _workout()}, changes=[{"kind": "add", "date": "2026-01-07", "workout": bad_key}]
        )
        _, probs = _plan_checks.check_plan(1, p, package, known, MONDAY)
        assert any("w1 to w99" in msg for msg in probs), f"expected key refusal for {bad_key!r}"

    p_ok = _plan(ride, workouts={"w99": _workout()}, changes=[{"kind": "add", "date": "2026-01-07", "workout": "w99"}])
    _, probs_ok = _plan_checks.check_plan(1, p_ok, package, known, MONDAY)
    assert probs_ok == []

    action = _schema.Action(kind="plan", summary="Next week", reason="Easy base.", content=json.dumps(p_ok))
    r_ok = _schema.Reply(text=" ".join(["word"] * 200), figures=[], action=action)
    assert _checks.reply(r_ok, package, known, "chat", 1, MONDAY) == []

    r_long = _schema.Reply(text=" ".join(["word"] * 201), figures=[], action=action)
    probs_long = _checks.reply(r_long, package, known, "chat", 1, MONDAY)
    assert any("200 words" in msg for msg in probs_long)


def test_plan_size_cap_excludes_missed_sessions(ride):  # noqa: F811
    # Missed session earlier in the same week (before today=Wed Jan 7): 60 min — must NOT count
    today = date(2026, 1, 7)
    wid = calendar.save_workout(
        1, None, calendar.Workout.model_validate(_workout("Missed", 3600)), today, source="athlete"
    )
    calendar.schedule(1, wid, date(2026, 1, 6), today, source="athlete")

    plan_part = _plan_part.plan_part(1, today)
    plan_part["ride_minutes_by_week"]["2026-01-05"] = 20
    plan_part["max_week_ride_minutes"] = 60
    package = {"plan": plan_part}
    known = _checks.paths(package)

    # 20 ridden + 40 planned = 60 <= 60 -> accepted
    under = _plan(
        ride, workouts={"w1": _workout("Easy", 2400)}, changes=[{"kind": "add", "date": "2026-01-08", "workout": "w1"}]
    )
    under["window"]["from"] = today.isoformat()
    _, probs_under = _plan_checks.check_plan(1, under, package, known, today)
    assert probs_under == []

    # 20 ridden + 45 planned = 65 > 60 -> refused with cap in minutes
    over = _plan(
        ride, workouts={"w1": _workout("Long", 2700)}, changes=[{"kind": "add", "date": "2026-01-08", "workout": "w1"}]
    )
    over["window"]["from"] = today.isoformat()
    _, probs_over = _plan_checks.check_plan(1, over, package, known, today)
    assert any("60 minutes" in msg for msg in probs_over)


def test_hard_sessions_cap_two_accepted_three_refused(ride):  # noqa: F811
    plan_part = _plan_part.plan_part(1, MONDAY)
    plan_part["max_week_ride_minutes"] = 300
    plan_part["above_threshold_rides_by_week"][MONDAY.isoformat()] = 1
    package = {"plan": plan_part}
    known = _checks.paths(package)

    # 1 already done + 1 planned hard (high_pct > 105 even with intent='steady') = 2 -> accepted
    two = _plan(
        ride,
        workouts={"w1": _workout("VO2", 1200, intent="steady", low=100, high=110)},
        changes=[{"kind": "add", "date": "2026-01-07", "workout": "w1"}],
    )
    _, probs_two = _plan_checks.check_plan(1, two, package, known, MONDAY)
    assert probs_two == []

    # 1 already done + 2 planned hard = 3 -> refused
    three = _plan(
        ride,
        workouts={
            "w1": _workout("VO2", 1200, intent="steady", low=100, high=110),
            "w2": _workout("Hard", 1200, intent="hard", low=90, high=100),
        },
        changes=[
            {"kind": "add", "date": "2026-01-07", "workout": "w1"},
            {"kind": "add", "date": "2026-01-09", "workout": "w2"},
        ],
    )
    _, probs_three = _plan_checks.check_plan(1, three, package, known, MONDAY)
    assert any("at most 2" in msg for msg in probs_three)


def test_voice_refusal_retry_and_300_char_coach_error(fake, ride, monkeypatch):  # noqa: F811
    monkeypatch.setattr(_package, "today", lambda athlete_id: DAY)
    bad = _schema.Reply(text="You decide on w1 after checking day.load_7d.", figures=[])
    fake.replies = [bad, bad]
    with pytest.raises(api.CoachError) as exc_info:
        api.chat(1, "plan my week", kind="plan")
    assert len(fake.sent) == 2
    retry_msg = fake.sent[1]["messages"][-1]["content"][-1]["text"]
    assert "you decide" in retry_msg.lower()
    err_detail = str(exc_info.value).split("What was wrong: ", 1)[1]
    assert len(err_detail) <= 300
