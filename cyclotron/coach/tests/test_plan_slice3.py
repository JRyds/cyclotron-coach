"""Milestone 3 slice 3 tests: typed plan, store_plan_card, plan_part, reply allowance and max_tokens cut-off."""

from contextlib import contextmanager
from datetime import date
from types import SimpleNamespace

import pytest

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _checks, _client, _flow, _package, _plan, _plan_checks, _plan_part, _schema, _store
from cyclotron.coach.tests.test_coach import DAY, fake, ride  # noqa: F401 - pytest fixtures
from cyclotron.platform import api as platform
from cyclotron.settings import api as settings

MONDAY = date(2026, 1, 5)  # DAY in test_coach is Monday 2026-01-05
NEXT_MONDAY = date(2026, 1, 12)
WINDOW_END = date(2026, 1, 18)


def _easy_workout(name: str = "Easy Spin", duration_s: int = 1200) -> dict:
    return {
        "name": name,
        "intent": "easy",
        "items": [
            {
                "item": "step",
                "type": "active",
                "duration_kind": "time",
                "duration_s": duration_s,
                "target": {"kind": "power_pct_ftp", "low_pct": 55, "high_pct": 65},
            }
        ],
    }


def _good_plan_dict(ride_id: int, figure: str = "plan.rides.0.load.tss") -> dict:
    return {
        "window": {"from": MONDAY.isoformat(), "to": WINDOW_END.isoformat()},
        "weeks": [
            {
                "start": MONDAY.isoformat(),
                "reason": "Keep aerobic volume steady after Monday's ride.",
                "basis": {"ride": ride_id},
                "figures": [figure],
            },
            {
                "start": NEXT_MONDAY.isoformat(),
                "reason": "Hold two steady days next week based on recent load.",
                "basis": {"ride": ride_id},
                "figures": [figure],
            },
        ],
        "workouts": {"w1": _easy_workout("Easy Aerobic")},
        "changes": [
            {"kind": "add", "date": "2026-01-07", "workout": "w1"},
            {"kind": "add", "date": "2026-01-14", "workout": "w1"},
        ],
        "own_sessions": [],
    }


def test_good_two_week_plan_converts_and_stores_with_app_base_change_id(ride):  # noqa: F811
    # Seed a calendar change so latest_change_id > 0
    wid = calendar.save_workout(1, None, _easy_workout("Seed"), MONDAY, source="athlete")
    calendar.schedule(1, wid, date(2026, 1, 6), MONDAY, source="athlete")
    expected_change_id = calendar.latest_change_id(1)
    assert expected_change_id > 0

    package = {"plan": _plan_part.plan_part(1, MONDAY)}
    known = _checks.paths(package)
    raw = _good_plan_dict(ride)

    coach_plan, problems = _plan_checks.check_plan(1, raw, package, known, MONDAY)
    assert problems == []
    assert coach_plan is not None

    cal_plan, weeks = _plan.to_calendar_plan(coach_plan)
    assert cal_plan.window_from == MONDAY and cal_plan.window_to == WINDOW_END
    assert len(cal_plan.changes) == 2
    assert [w["start"] for w in weeks] == [MONDAY.isoformat(), NEXT_MONDAY.isoformat()]
    assert weeks[0]["basis"] == {"ride": ride}

    thread_id = _store.new_thread(1, "plan")
    msg1 = _store.add_message(1, thread_id, "coach", "reply", "First plan")
    a1 = _plan_checks.store_plan_card(1, msg1, "Two easy weeks", "Based on Monday's ride.", coach_plan)

    stored = _store.open_actions(1, "plan")
    assert len(stored) == 1 and stored[0]["id"] == a1
    proposal = stored[0]["proposal"]
    assert set(proposal.keys()) == {"summary", "reason", "content", "base_change_id"}
    assert proposal["base_change_id"] == expected_change_id
    assert set(proposal["content"].keys()) == {"plan", "weeks"}
    assert calendar.Plan.model_validate(proposal["content"]["plan"]) == cal_plan

    # Storing a second plan card supersedes the first while keeping the new one open
    msg2 = _store.add_message(1, thread_id, "coach", "reply", "Revised plan")
    a2 = _plan_checks.store_plan_card(1, msg2, "Revised easy weeks", "Updated.", coach_plan)
    open_now = _store.open_actions(1, "plan")
    assert [a["id"] for a in open_now] == [a2]
    all_actions = {a["id"]: a["status"] for a in _store.actions(1)}
    assert all_actions[a1] == "superseded" and all_actions[a2] == "open"


def test_typical_week_allowed_without_rides_and_midweek_monday_start_accepted():
    athletes.save_profile(1, name="Test", time_zone="Europe/Madrid", sex="male")
    wednesday = date(2026, 1, 7)
    package = {"plan": _plan_part.plan_part(1, wednesday)}
    assert package["plan"]["rides"] == []
    known = _checks.paths(package)
    raw = {
        "window": {"from": wednesday.isoformat(), "to": WINDOW_END.isoformat()},
        "weeks": [
            {
                "start": MONDAY.isoformat(),
                "reason": "No rides in 14 days, so plan from typical week.",
                "basis": {"typical_week": True},
                "figures": [],
            }
        ],
        "workouts": {"w1": _easy_workout()},
        "changes": [{"kind": "add", "date": "2026-01-08", "workout": "w1"}],
    }
    coach_plan, problems = _plan_checks.check_plan(1, raw, package, known, wednesday)
    assert problems == [] and coach_plan is not None


def test_cutoff_max_tokens_on_plan_capable_call_saves_nothing_and_shows_message(ride, monkeypatch):  # noqa: F811
    class CutoffFake:
        def __init__(self):
            self.sent = []
            self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self.stream))

        @contextmanager
        def stream(self, **kwargs):
            self.sent.append(kwargs)
            usage = SimpleNamespace(
                input_tokens=100, output_tokens=6000, cache_read_input_tokens=0, cache_creation_input_tokens=0
            )
            yield SimpleNamespace(
                get_final_message=lambda: SimpleNamespace(usage=usage, stop_reason="max_tokens", parsed_output=None)
            )

    cutoff = CutoffFake()
    monkeypatch.setattr(_client, "client", lambda key: cutoff)
    settings.set("anthropic_key", "sk-test")

    with pytest.raises(_flow.CoachError, match=r"^The coach ran out of room\. Ask for one week\.$"):
        _flow.ask(
            1,
            "plan",
            "chat",
            MONDAY,
            {"date": MONDAY.isoformat()},
            [],
            _schema.Reply,
            lambda r, pkg, known: [],
            allow_plan=True,
        )

    assert len(cutoff.sent) == 1  # no retry on max_tokens cut-off
    assert cutoff.sent[0]["max_tokens"] == _client.PLAN_REPLY_TOKENS + _client.THINKING_TOKENS
    with platform.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM coach_packages WHERE athlete_id = 1").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM coach_actions WHERE athlete_id = 1").fetchone()[0] == 0


def test_plan_part_seeded_athlete_and_above_threshold_count(ride):  # noqa: F811
    activities.set_input(1, ride, label="steady", rpe=5)
    wid = calendar.save_workout(1, None, _easy_workout("Base Ride"), MONDAY, source="athlete")
    past_sid = calendar.schedule(1, wid, date(2026, 1, 2), MONDAY, source="athlete")
    future_sid = calendar.schedule(1, wid, date(2026, 1, 8), MONDAY, source="coach")
    in_note = calendar.add_note(1, date(2026, 1, 9), "Travel", "Evening flight")
    calendar.add_note(1, date(2026, 1, 25), "Outside", "Beyond window")

    part = _plan_part.plan_part(1, MONDAY)
    assert part["window"] == {"from": MONDAY.isoformat(), "to": WINDOW_END.isoformat()}
    assert part["base_change_id"] == calendar.latest_change_id(1)
    assert [n["id"] for n in part["notes"]] == [in_note]
    assert [w["name"] for w in part["library_workouts"]] == ["Base Ride"]

    by_sid = {s["id"]: s for s in part["sessions"]}
    assert by_sid[past_sid]["missed"] is True and by_sid[past_sid]["source"] == "athlete"
    assert by_sid[future_sid]["missed"] is False and by_sid[future_sid]["source"] == "coach"
    assert by_sid[future_sid]["planned_minutes"] == 20

    assert len(part["rides"]) == 1
    r0 = part["rides"][0]
    assert r0["id"] == ride and r0["date"] == MONDAY.isoformat()
    assert r0["intent"] == "Steady" and r0["rpe"] == 5
    assert r0["minutes"] is not None and "tss" in r0["load"] and "trimp" in r0["load"]

    # Stored efforts / HR bands drive above_threshold_rides_by_week
    bundle = analysis.bundle(1, ride)[0]
    efforts = (bundle.get("cycling") or {}).get("efforts") or []
    expected_above = 1 if any(e.get("kind") in ("vo2max", "anaerobic") for e in efforts) else 0
    assert part["above_threshold_rides_by_week"] == {MONDAY.isoformat(): expected_above, "2026-01-12": 0}

    # Plan part is kept out of activity_package and general_package until slice 5
    assert "plan" not in _package.general_package(1, MONDAY)
    assert "plan" not in _package.activity_package(1, activities.get(1, ride))


def test_plan_part_above_threshold_count_with_vo2max_and_missing_figures(ride, monkeypatch):  # noqa: F811
    real_bundle = analysis.bundle
    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [
            {
                **real_bundle(aid, act_id)[0],
                "cycling": {**(real_bundle(aid, act_id)[0].get("cycling") or {}), "efforts": [{"kind": "vo2max"}]},
                "bands": {"basis": "power", "low_s": 600, "high_s": 300, "above_s": 180},
            }
        ],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] == 1

    monkeypatch.setattr(
        analysis,
        "bundle",
        lambda aid, act_id: [{"cycling": {}, "hr": {}, "bands": None}],
    )
    assert _plan_part.plan_part(1, MONDAY)["above_threshold_rides_by_week"][MONDAY.isoformat()] is None


def test_reply_allowance_6000_only_when_plan_capable(fake, ride):  # noqa: F811
    for kind in ("plan", "chat", "note", "reply", "check"):
        assert _client.plan_capable(kind) is True
    for kind in ("onboarding", "flag", "weekly", "key_test"):
        assert _client.plan_capable(kind) is False

    ok = _schema.Reply(text="Done.", figures=[])
    fake.replies = [ok, ok, ok]
    pkg = {"date": MONDAY.isoformat()}

    # plan-capable kind with allow_plan=True -> 6000 + 12000 = 18000
    _flow.ask(1, "plan", "chat", MONDAY, pkg, [], _schema.Reply, lambda r, p, k: [], allow_plan=True)
    # plan-capable kind with allow_plan=False -> 3000 + 12000 = 15000
    _flow.ask(1, "chat", "chat", MONDAY, pkg, [], _schema.Reply, lambda r, p, k: [], allow_plan=False)
    # non-plan-capable kind even with allow_plan=True -> 3000 + 12000 = 15000
    _flow.ask(1, "onboarding", "onboarding", MONDAY, pkg, [], _schema.Reply, lambda r, p, k: [], allow_plan=True)

    assert [s["max_tokens"] for s in fake.sent] == [
        _client.PLAN_REPLY_TOKENS + _client.THINKING_TOKENS,
        _client.REPLY_TOKENS + _client.THINKING_TOKENS,
        _client.REPLY_TOKENS + _client.THINKING_TOKENS,
    ]
