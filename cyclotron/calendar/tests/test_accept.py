"""Tests for calendar.accept: atomic apply, rollback, stale refusal, test adds, library_id, and athlete isolation."""

from datetime import date, timedelta

import pytest

from cyclotron.athletes import api as athletes
from cyclotron.calendar import _sessions, api as calendar
from cyclotron.platform import api as platform


def _workout(name: str, duration_s: int = 1800, intent: str | None = "steady") -> calendar.Workout:
    return calendar.Workout(
        name=name,
        intent=intent,
        items=[calendar.Step(type="active", duration_kind="time", duration_s=duration_s)],
    )


def _save_and_schedule(
    athlete_id: int,
    name: str,
    day: date,
    today: date,
    source: str = "coach",
    intent: str | None = "steady",
) -> tuple[int, int]:
    wid = calendar.save_workout(athlete_id, None, _workout(name, intent=intent), today, source=source)
    assert isinstance(wid, int)
    sid = calendar.schedule(athlete_id, wid, day, today, source=source)
    return wid, sid


def _counts() -> tuple[int, int, int]:
    with platform.connect() as conn:
        w = conn.execute("SELECT COUNT(*) FROM calendar_workouts").fetchone()[0]
        s = conn.execute("SELECT COUNT(*) FROM calendar_sessions").fetchone()[0]
        c = conn.execute("SELECT COUNT(*) FROM calendar_changes").fetchone()[0]
    return w, s, c


def test_accept_applies_adds_move_and_remove_in_one_card():
    today = date(2026, 12, 16)  # Wednesday
    athletes.save_profile(1, time_zone="Europe/Madrid")
    _, s_move = _save_and_schedule(1, "Old Steady", date(2026, 12, 17), today, source="coach")
    _, s_rem = _save_and_schedule(1, "Old Easy", date(2026, 12, 18), today, source="coach")
    base = calendar.latest_change_id(1)
    assert base > 0

    plan = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"A": _workout("Z2 Base", 3600, "easy"), "B": _workout("Threshold 2x20", 2400, "hard")},
        changes=[
            {"kind": "add", "date": date(2026, 12, 16), "workout": "A"},
            {"kind": "add", "date": date(2026, 12, 19), "workout": "B"},
            {"kind": "add", "date": date(2026, 12, 21), "workout": "A"},
            {"kind": "move", "session_id": s_move, "date": date(2026, 12, 20)},
            {"kind": "remove", "session_id": s_rem},
        ],
    )

    created = calendar.accept(1, plan, today, coach_action_id=42, base_change_id=base)
    assert len(created) == 4  # 3 adds + 1 moved replacement

    current = calendar.sessions(1, today, date(2026, 12, 27), today)
    assert [(s.local_date, s.name, s.source) for s in current] == [
        ("2026-12-16", "Z2 Base", "coach"),
        ("2026-12-19", "Threshold 2x20", "coach"),
        ("2026-12-20", "Old Steady", "coach"),
        ("2026-12-21", "Z2 Base", "coach"),
    ]
    assert calendar.session(1, s_move, today) is None
    assert calendar.session(1, s_rem, today) is None

    new_changes = calendar.changes(1, after_id=base)
    assert [c["change"] for c in new_changes] == ["added", "added", "added", "moved", "removed"]
    assert all(c["source"] == "coach" for c in new_changes)
    assert all(c["via"] == "coach_card" for c in new_changes)
    assert all(c["coach_action_id"] == 42 for c in new_changes)
    assert [c["id"] for c in new_changes] == sorted(c["id"] for c in new_changes)
    assert calendar.latest_change_id(1) == new_changes[-1]["id"]
    # Workout A was saved once and reused for both adds
    assert len(calendar.workouts(1)) == 4


def test_accept_rolls_back_all_on_error_inside_transaction(monkeypatch):
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    _, s_move = _save_and_schedule(1, "Keep Me", date(2026, 12, 17), today, source="coach")
    base = calendar.latest_change_id(1)
    before_counts = _counts()

    def boom(*args, **kwargs):
        raise RuntimeError("simulated mid-transaction failure")

    monkeypatch.setattr(_sessions, "_move_conn", boom)
    plan = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"A": _workout("Never Saved")},
        changes=[
            {"kind": "add", "date": date(2026, 12, 16), "workout": "A"},
            {"kind": "move", "session_id": s_move, "date": date(2026, 12, 20)},
        ],
    )

    with pytest.raises(RuntimeError, match="simulated mid-transaction failure"):
        calendar.accept(1, plan, today, coach_action_id=7, base_change_id=base)

    assert _counts() == before_counts
    assert calendar.session(1, s_move, today).local_date == "2026-12-17"
    assert calendar.latest_change_id(1) == base


def test_accept_stale_after_external_change_and_on_second_accept():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    wid = calendar.save_workout(1, None, _workout("Existing"), today)
    assert isinstance(wid, int)
    base = calendar.latest_change_id(1)

    plan = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"A": _workout("New Ride")},
        changes=[{"kind": "add", "date": date(2026, 12, 18), "workout": "A"}],
    )

    # External change invalidates base_change_id
    calendar.schedule(1, wid, date(2026, 12, 17), today)
    before = _counts()
    with pytest.raises(calendar.Stale) as exc_info:
        calendar.accept(1, plan, today, coach_action_id=10, base_change_id=base)
    assert str(exc_info.value) == "Your calendar changed since the coach wrote this. Ask the coach again."
    assert _counts() == before

    # Accepting with fresh base succeeds; a second accept of the same card is refused as stale
    fresh_base = calendar.latest_change_id(1)
    calendar.accept(1, plan, today, coach_action_id=11, base_change_id=fresh_base)
    after_first = _counts()
    with pytest.raises(calendar.Stale) as exc2:
        calendar.accept(1, plan, today, coach_action_id=11, base_change_id=fresh_base)
    assert str(exc2.value) == "Your calendar changed since the coach wrote this. Ask the coach again."
    assert _counts() == after_first


def test_accept_schedules_test_workout_as_coach():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    base = calendar.latest_change_id(1)

    plan = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"T": _workout("20-minute FTP Test", 1200, intent="test_20min")},
        changes=[{"kind": "add", "date": date(2026, 12, 19), "workout": "T"}],
    )
    created = calendar.accept(1, plan, today, coach_action_id=15, base_change_id=base)
    assert len(created) == 1
    sess = calendar.session(1, created[0], today)
    assert sess is not None
    assert sess.source == "coach"
    assert sess.intent == "test_20min"
    assert sess.local_date == "2026-12-19"


def test_accept_library_id_reuses_workout_and_refuses_deleted_or_other_athlete():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    athletes.save_profile(2, time_zone="Europe/Madrid")
    wid1 = calendar.save_workout(1, None, _workout("My Endurance"), today)
    wid_del = calendar.save_workout(1, None, _workout("Deleted"), today)
    wid2 = calendar.save_workout(2, None, _workout("Athlete 2 Ride"), today)
    assert isinstance(wid1, int) and isinstance(wid_del, int) and isinstance(wid2, int)
    calendar.delete_workout(1, wid_del, today)

    base = calendar.latest_change_id(1)
    workouts_before = len(calendar.workouts(1))
    good = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        changes=[{"kind": "add", "date": date(2026, 12, 18), "library_id": wid1}],
    )
    created = calendar.accept(1, good, today, coach_action_id=20, base_change_id=base)
    assert len(created) == 1
    assert len(calendar.workouts(1)) == workouts_before
    assert calendar.session(1, created[0], today).workout_id == wid1

    for bad_wid in (wid_del, wid2, 99999):
        bad = calendar.Plan(
            window_from=today,
            window_to=date(2026, 12, 27),
            changes=[{"kind": "add", "date": date(2026, 12, 19), "library_id": bad_wid}],
        )
        with pytest.raises(calendar.Refused):
            calendar.accept(1, bad, today, coach_action_id=21, base_change_id=calendar.latest_change_id(1))


def test_accept_two_athletes_are_isolated_and_validation_limits():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    athletes.save_profile(2, time_zone="Europe/Madrid")
    assert calendar.latest_change_id(1) == 0
    assert calendar.latest_change_id(2) == 0

    plan = calendar.Plan(
        window_from=today,
        window_to=date(2026, 12, 27),
        workouts={"A": _workout("Athlete 1 Only")},
        changes=[{"kind": "add", "date": date(2026, 12, 17), "workout": "A"}],
    )
    calendar.accept(1, plan, today, coach_action_id=30, base_change_id=0)
    assert calendar.latest_change_id(1) > 0
    assert calendar.latest_change_id(2) == 0
    assert calendar.sessions(2, today, date(2026, 12, 27), today) == []

    # Invalid coach_action_id
    with pytest.raises(ValueError, match="positive integer"):
        calendar.accept(2, plan, today, coach_action_id=0, base_change_id=0)

    # Plan model limits: > 40 changes, unused workout key
    too_many = {
        "window_from": today,
        "window_to": date(2026, 12, 27),
        "workouts": {"A": _workout("Short")},
        "changes": [{"kind": "add", "date": today + timedelta(days=i % 5), "workout": "A"} for i in range(41)],
    }
    assert calendar.preview(2, too_many, today).problems
    unused = {
        "window_from": today,
        "window_to": date(2026, 12, 27),
        "workouts": {"A": _workout("Used"), "B": _workout("Unused")},
        "changes": [{"kind": "add", "date": today, "workout": "A"}],
    }
    assert calendar.preview(2, unused, today).problems
