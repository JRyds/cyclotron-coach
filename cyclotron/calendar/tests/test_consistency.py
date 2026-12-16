"""Tests for calendar.consistency() (last 4 full Monday-to-Sunday weeks)."""

from datetime import date

import pytest

from cyclotron.activities import api as activities
from cyclotron.calendar import api as calendar
from cyclotron.platform import api as platform
from tests import fit_samples


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("CYCLOTRON_DATA_DIR", str(tmp_path))
    platform.migrate_all()
    return tmp_path


def _add_ride(garmin_id: str, day: date, workout_name: str | None = None) -> int:
    path = platform.data_path() / f"fit/1/{garmin_id}.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride())
    aid = activities.add_from_fit(1, garmin_id, f"fit/1/{garmin_id}.fit", {})
    with platform.connect() as conn:
        start = f"{day.isoformat()}T08:00:00+00:00"
        conn.execute(
            "UPDATE activities_items SET start_utc = ?, start_local = ?, local_date = ?, workout_name = ? WHERE id = ?",
            (start, start, day.isoformat(), workout_name, aid),
        )
    return aid


def _save_workout(today: date, name: str = "Steady Z2") -> int:
    w = calendar.Workout(
        name=name,
        intent="steady",
        items=[calendar.Step(type="active", duration_kind="time", duration_s=1800)],
    )
    return calendar.save_workout(1, None, w, today)


def test_consistency_matched_unmatched_moved_deleted_and_partial_week(env):
    # Wednesday 2026-12-16 -> current week starts Mon 2026-12-14.
    # Last 4 full Mon-Sun weeks: 2026-11-16 .. 2026-12-13.
    today = date(2026, 12, 16)
    wid = _save_workout(today, "Endurance 60")

    # 1. Matched session inside window (2026-11-20)
    s1 = calendar.schedule(1, wid, date(2026, 11, 20), today)
    r1 = _add_ride("r1", date(2026, 11, 20))
    calendar.match_by_hand(1, s1, r1)

    # 2. Unmatched session inside window (2026-11-25) with an unmatched ride on ANOTHER day (2026-11-26) -> missed
    calendar.schedule(1, wid, date(2026, 11, 25), today)
    _add_ride("r_other_day", date(2026, 11, 26))

    # 3. Session scheduled inside window then moved OUT to the current partial week -> not counted
    s3 = calendar.schedule(1, wid, date(2026, 12, 1), today)
    calendar.move(1, s3, date(2026, 12, 15), today)

    # 4. Session scheduled inside window then deleted -> not counted
    s4 = calendar.schedule(1, wid, date(2026, 12, 5), today)
    calendar.remove(1, s4, today)

    # 5. Session in current partial week (2026-12-14) with a matched ride -> must NOT be counted
    s5 = calendar.schedule(1, wid, date(2026, 12, 14), today)
    r5 = _add_ride("r5", date(2026, 12, 14))
    calendar.match_by_hand(1, s5, r5)

    res = calendar.consistency(1, today)
    assert res["has_plan"] is True
    assert res["start"] == "2026-11-16"
    assert res["end"] == "2026-12-13"
    assert res["planned"] == 2
    assert res["done"] == 1
    assert res["pct"] == 50


def test_consistency_fallback_when_no_planned_sessions(env):
    today = date(2026, 12, 16)
    # 3 rides across 2 distinct full weeks in [2026-11-16, 2026-12-13], plus 1 ride in current week (ignored)
    _add_ride("f1", date(2026, 11, 17))
    _add_ride("f2", date(2026, 11, 19))
    _add_ride("f3", date(2026, 12, 10))
    _add_ride("f_cur", date(2026, 12, 15))

    res = calendar.consistency(1, today)
    assert res["has_plan"] is False
    assert res["planned"] == 0
    assert res["rides"] == 3
    assert res["active_weeks"] == 2
    assert res["seconds"] == 3600  # 3 x 20-min rides
