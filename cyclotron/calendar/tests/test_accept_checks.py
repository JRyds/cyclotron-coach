"""Tests for calendar.accept / calendar.preview checks: protected sessions, own_sessions, window, workouts, preview."""

from datetime import date

import pytest

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.platform import api as platform
from tests import fit_samples


def _workout(name: str, duration_s: int = 1800, intent: str | None = "steady") -> calendar.Workout:
    return calendar.Workout(
        name=name,
        intent=intent,
        items=[calendar.Step(type="active", duration_kind="time", duration_s=duration_s)],
    )


def _counts() -> tuple[int, int, int]:
    with platform.connect() as conn:
        w = conn.execute("SELECT COUNT(*) FROM calendar_workouts").fetchone()[0]
        s = conn.execute("SELECT COUNT(*) FROM calendar_sessions").fetchone()[0]
        c = conn.execute("SELECT COUNT(*) FROM calendar_changes").fetchone()[0]
    return w, s, c


def _assert_same_refusal(athlete_id: int, plan: calendar.Plan | dict, today: date) -> list[str]:
    before = _counts()
    prev = calendar.preview(athlete_id, plan, today)
    assert prev.problems
    assert prev.added == [] and prev.moved == [] and prev.removed == []
    assert _counts() == before
    with pytest.raises(calendar.Refused) as exc_info:
        calendar.accept(
            athlete_id, plan, today, coach_action_id=99, base_change_id=calendar.latest_change_id(athlete_id)
        )
    assert exc_info.value.problems == prev.problems
    assert str(exc_info.value) == " ".join(prev.problems)
    assert _counts() == before
    return prev.problems


def test_refuses_past_matched_replaced_and_other_athlete_sessions():
    r_path = platform.data_path() / "fit/1/matched.fit"
    r_path.parent.mkdir(parents=True, exist_ok=True)
    r_path.write_bytes(fit_samples.workout_ride())
    act_id = activities.add_from_fit(1, "matched", "fit/1/matched.fit", {"activityName": "Ride"})
    today = date.fromisoformat(activities.get(1, act_id)["local_date"])
    athletes.save_profile(1, time_zone="Europe/Madrid")
    athletes.save_profile(2, time_zone="Europe/Madrid")

    wid1 = calendar.save_workout(1, None, _workout("Coach Ride"), today, source="coach")
    wid2 = calendar.save_workout(2, None, _workout("Other Ride"), today, source="coach")
    assert isinstance(wid1, int) and isinstance(wid2, int)

    s_past = calendar.schedule(1, wid1, date.fromordinal(today.toordinal() - 1), today, source="coach")
    s_matched = calendar.schedule(1, wid1, today, today, source="coach")
    calendar.match_by_hand(1, s_matched, act_id)
    s_replaced = calendar.schedule(1, wid1, date.fromordinal(today.toordinal() + 1), today, source="coach")
    calendar.move(1, s_replaced, date.fromordinal(today.toordinal() + 2), today, source="coach")
    s_other = calendar.schedule(2, wid2, date.fromordinal(today.toordinal() + 1), today, source="coach")

    _, win_end = calendar.window(today)
    for sid in (s_past, s_matched, s_replaced, s_other):
        plan_move = calendar.Plan(
            window_from=today,
            window_to=win_end,
            changes=[{"kind": "move", "session_id": sid, "date": date.fromordinal(today.toordinal() + 3)}],
        )
        _assert_same_refusal(1, plan_move, today)
        plan_rem = calendar.Plan(
            window_from=today,
            window_to=win_end,
            changes=[{"kind": "remove", "session_id": sid}],
        )
        _assert_same_refusal(1, plan_rem, today)


def test_athlete_placed_session_protection_and_own_sessions_rules():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    wid = calendar.save_workout(1, None, _workout("Club Ride"), today, source="athlete")
    assert isinstance(wid, int)
    s_own = calendar.schedule(1, wid, date(2026, 12, 18), today, source="athlete")
    s_other_own = calendar.schedule(1, wid, date(2026, 12, 19), today, source="athlete")

    # Unlisted athlete session -> refused
    unlisted = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        changes=[{"kind": "move", "session_id": s_own, "date": date(2026, 12, 20)}],
    )
    _assert_same_refusal(1, unlisted, today)

    # Listed session that is not moved or removed -> refused
    unused_listed = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        changes=[{"kind": "move", "session_id": s_own, "date": date(2026, 12, 20)}],
        own_sessions=[
            {"session_id": s_own, "reason": "Keep hard days apart."},
            {"session_id": s_other_own, "reason": "Not actually changed."},
        ],
    )
    _assert_same_refusal(1, unused_listed, today)

    # Listed with reason -> accepted; moved session stays source='athlete', log row is source='coach'
    good = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        changes=[{"kind": "move", "session_id": s_own, "date": date(2026, 12, 20)}],
        own_sessions=[{"session_id": s_own, "reason": "Keep hard days apart."}],
    )
    base = calendar.latest_change_id(1)
    created = calendar.accept(1, good, today, coach_action_id=55, base_change_id=base)
    assert len(created) == 1
    moved = calendar.session(1, created[0], today)
    assert moved is not None
    assert moved.source == "athlete"
    assert moved.local_date == "2026-12-20"
    log = calendar.changes(1, after_id=base)
    assert len(log) == 1
    assert log[0]["source"] == "coach"
    assert log[0]["via"] == "coach_card"
    assert log[0]["coach_action_id"] == 55


def test_window_helper_and_window_bounds_refusals():
    # Monday -> 14 days inclusive (Mon 14 Dec to Sun 27 Dec)
    mon_from, mon_to = calendar.window(date(2026, 12, 14))
    assert (mon_from, mon_to) == (date(2026, 12, 14), date(2026, 12, 27))
    assert (mon_to - mon_from).days + 1 == 14
    # Wednesday -> Sun of next week
    assert calendar.window(date(2026, 12, 16)) == (date(2026, 12, 16), date(2026, 12, 27))
    # Friday -> Sun two weeks out (two full upcoming weeks)
    assert calendar.window(date(2026, 12, 18)) == (date(2026, 12, 18), date(2027, 1, 3))
    # Sunday -> Sun two weeks out (15 days inclusive)
    assert calendar.window(date(2026, 12, 20)) == (date(2026, 12, 20), date(2027, 1, 3))

    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    w = _workout("Tempo")

    # Window starts before today
    _assert_same_refusal(
        1,
        calendar.Plan(
            window_from=date(2026, 12, 15),
            window_to=date(2026, 12, 27),
            workouts={"A": w},
            changes=[{"kind": "add", "date": date(2026, 12, 16), "workout": "A"}],
        ),
        today,
    )
    # Window ends after Sunday of next week
    _assert_same_refusal(
        1,
        calendar.Plan(
            window_from=today,
            window_to=date(2026, 12, 28),
            workouts={"A": w},
            changes=[{"kind": "add", "date": date(2026, 12, 18), "workout": "A"}],
        ),
        today,
    )
    # Change date outside plan's own narrower window
    _assert_same_refusal(
        1,
        calendar.Plan(
            window_from=today,
            window_to=date(2026, 12, 20),
            workouts={"A": w},
            changes=[{"kind": "add", "date": date(2026, 12, 21), "workout": "A"}],
        ),
        today,
    )


def test_invalid_workouts_refused_and_valid_sibling_not_saved():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")

    # Unknown intent (dict) alongside a valid workout
    bad_intent = {
        "window_from": today,
        "window_to": date(2026, 12, 27),
        "workouts": {
            "A": _workout("Valid Ride").model_dump(),
            "B": {
                "name": "Bad Intent",
                "intent": "not_a_real_intent",
                "items": [{"type": "active", "duration_kind": "time", "duration_s": 1200}],
            },
        },
        "changes": [
            {"kind": "add", "date": date(2026, 12, 16), "workout": "A"},
            {"kind": "add", "date": date(2026, 12, 17), "workout": "B"},
        ],
    }
    _assert_same_refusal(1, bad_intent, today)

    # Step with no duration (dict) alongside a valid workout
    bad_step = {
        "window_from": today,
        "window_to": date(2026, 12, 27),
        "workouts": {
            "A": _workout("Valid Ride").model_dump(),
            "B": {"name": "No Duration", "items": [{"type": "active", "duration_kind": "time"}]},
        },
        "changes": [
            {"kind": "add", "date": date(2026, 12, 16), "workout": "A"},
            {"kind": "add", "date": date(2026, 12, 17), "workout": "B"},
        ],
    }
    _assert_same_refusal(1, bad_step, today)

    # Non-ERG 3-minute rule violation via check_workout
    short_target = calendar.Workout(
        name="Too Short",
        items=[
            calendar.Step(
                type="active",
                duration_kind="time",
                duration_s=60,
                target=calendar.Target(kind="power_zone", zone=5),
            )
        ],
    )
    bad_erg = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"A": _workout("Valid Ride"), "B": short_target},
        changes=[
            {"kind": "add", "date": date(2026, 12, 16), "workout": "A"},
            {"kind": "add", "date": date(2026, 12, 17), "workout": "B"},
        ],
    )
    _assert_same_refusal(1, bad_erg, today)


def test_preview_good_plan_details_and_writes_nothing():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    wid_own = calendar.save_workout(1, None, _workout("Rider Ride", 3600, "easy"), today, source="athlete")
    wid_coach = calendar.save_workout(1, None, _workout("Old Coach", 1800, "hard"), today, source="coach")
    assert isinstance(wid_own, int) and isinstance(wid_coach, int)
    s_own = calendar.schedule(1, wid_own, date(2026, 12, 17), today, source="athlete")
    s_coach = calendar.schedule(1, wid_coach, date(2026, 12, 18), today, source="coach")

    before = _counts()
    plan = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"A": _workout("Fresh Tempo", 2700, "steady")},
        changes=[
            {"kind": "add", "date": date(2026, 12, 19), "workout": "A"},
            {"kind": "move", "session_id": s_own, "date": date(2026, 12, 20)},
            {"kind": "remove", "session_id": s_coach},
        ],
        own_sessions=[{"session_id": s_own, "reason": "More recovery after Wednesday."}],
    )
    res = calendar.preview(1, plan, today)
    assert _counts() == before
    assert res.problems == []
    assert len(res.added) == 1
    assert (res.added[0].date, res.added[0].name, res.added[0].intent, res.added[0].duration) == (
        date(2026, 12, 19),
        "Fresh Tempo",
        "steady",
        "45:00",
    )
    assert res.added[0].workout.name == "Fresh Tempo"

    assert len(res.moved) == 1
    m = res.moved[0]
    assert (m.session_id, m.from_date, m.to_date, m.name, m.own_session, m.reason) == (
        s_own,
        date(2026, 12, 17),
        date(2026, 12, 20),
        "Rider Ride",
        True,
        "More recovery after Wednesday.",
    )

    assert len(res.removed) == 1
    r = res.removed[0]
    assert (r.session_id, r.date, r.name, r.own_session, r.reason) == (
        s_coach,
        date(2026, 12, 18),
        "Old Coach",
        False,
        None,
    )
