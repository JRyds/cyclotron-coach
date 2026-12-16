"""Tests for versioned workouts, planned sessions CRUD, change log, and calendar notes."""

from datetime import date

import pytest

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar


def _make_workout(
    athlete_id: int, name: str, today: date, duration_s: int = 1200, intent: str | None = "steady"
) -> int:
    wid = calendar.save_workout(
        athlete_id,
        None,
        calendar.Workout(
            name=name,
            intent=intent,
            items=[calendar.Step(type="active", duration_kind="time", duration_s=duration_s)],
        ),
        today,
    )
    assert isinstance(wid, int)
    return wid


def test_versioned_edit_moves_only_today_and_later_unmatched_sessions():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    wid = _make_workout(1, "Threshold v1", today, duration_s=1200)

    s_past = calendar.schedule(1, wid, date(2026, 12, 15), today)
    s_today = calendar.schedule(1, wid, today, today)
    s_future = calendar.schedule(1, wid, date(2026, 12, 18), today)

    # Save v2 with a new name
    saved = calendar.save_workout(
        1,
        wid,
        calendar.Workout(
            name="Threshold v2",
            items=[calendar.Step(type="active", duration_kind="time", duration_s=1800)],
        ),
        today,
    )
    assert saved == wid
    assert calendar.workout(1, wid).version_no == 2

    all_s = calendar.sessions(1, date(2026, 12, 14), date(2026, 12, 20), today)
    by_day = {s.local_date: s for s in all_s}
    assert by_day["2026-12-15"].id == s_past
    assert by_day["2026-12-15"].name == "Threshold v1"
    assert by_day["2026-12-15"].missed is True
    assert by_day["2026-12-16"].id != s_today
    assert by_day["2026-12-16"].name == "Threshold v2"
    assert by_day["2026-12-16"].missed is False
    assert by_day["2026-12-18"].id != s_future
    assert by_day["2026-12-18"].planned_s == 1800

    # Change log captured 3 added + 2 changed
    log = calendar.changes(1)
    assert [c["change"] for c in log] == ["added", "added", "added", "changed", "changed"]
    assert log[-1]["via"] == "workout"
    assert calendar.changes(1, after_id=log[2]["id"]) == log[3:]


def test_move_remove_duplicate_and_delete_workout():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    wid = _make_workout(1, "Endurance", today)

    dup_id = calendar.duplicate_workout(1, wid)
    assert dup_id is not None and dup_id != wid
    assert calendar.workout(1, dup_id).workout.name == "Endurance (copy)"

    s_past = calendar.schedule(1, wid, date(2026, 12, 14), today)
    s_fut = calendar.schedule(1, wid, date(2026, 12, 17), today)
    moved_id = calendar.move(1, s_fut, date(2026, 12, 19), today)
    assert moved_id != s_fut
    assert calendar.session(1, s_fut, today) is None
    assert calendar.session(1, moved_id, today).local_date == "2026-12-19"

    assert calendar.future_sessions(1, wid, today) == ["2026-12-19"]
    assert calendar.delete_workout(1, wid, today) is True
    assert calendar.workout(1, wid) is None
    # Past session survives soft-delete; future session was removed
    remaining = calendar.sessions(1, date(2026, 12, 1), date(2026, 12, 31), today)
    assert [s.id for s in remaining] == [s_past]
    assert remaining[0].name == "Endurance"

    # Remove the past session directly
    calendar.remove(1, s_past, today)
    assert calendar.sessions(1, date(2026, 12, 1), date(2026, 12, 31), today) == []


def test_save_workout_enforces_non_erg_rule():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    short = calendar.Workout(
        name="Short",
        items=[
            calendar.Step(
                type="active",
                duration_kind="time",
                duration_s=60,
                target=calendar.Target(kind="power_zone", zone=5),
            )
        ],
    )
    res = calendar.save_workout(1, None, short, today)
    assert isinstance(res, list) and len(res) == 1

    athletes.set_ride_setting(1, "erg", 1.0, today)
    wid = calendar.save_workout(1, None, short, today)
    assert isinstance(wid, int)


def test_calendar_notes_crud_and_history():
    d1, d2 = date(2026, 12, 16), date(2026, 12, 17)
    with pytest.raises(ValueError):
        calendar.add_note(1, d1, "   ")

    nid = calendar.add_note(1, d1, "Strength", "45 min gym")
    assert calendar.note(1, nid)["title"] == "Strength"

    nid2 = calendar.edit_note(1, nid, d2, "Strength & core", "50 min")
    assert nid2 != nid
    assert calendar.note(1, nid) is None
    assert calendar.note(1, nid2)["local_date"] == "2026-12-17"
    assert len(calendar.notes(1, d1, d2)) == 1

    assert calendar.delete_note(1, nid2) is True
    assert calendar.notes(1, d1, d2) == []
    assert calendar.delete_note(1, nid2) is False
