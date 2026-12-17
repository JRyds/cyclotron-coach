"""Tests for Part D plan inputs: 42-day lookback, weekly ride minutes/cap, above-threshold by week, ftp_check."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.coach import _plan_part
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends


def _insert_activity(athlete_id: int, gid: str, sport: str, local_date: str, timer_s: float, hidden: int = 0) -> int:
    with platform.connect() as conn:
        cur = conn.execute(
            "INSERT INTO activities_items (athlete_id, garmin_activity_id, fit_path, fit_reader_version, sport, "
            "name, start_utc, start_local, local_date, timer_s, sessions, hidden, added_utc) "
            "VALUES (?, ?, 'f.fit', 1, ?, 'Test', ?, ?, ?, ?, 1, ?, ?)",
            (
                athlete_id,
                gid,
                sport,
                f"{local_date}T09:00:00Z",
                f"{local_date}T09:00:00",
                local_date,
                timer_s,
                hidden,
                platform.utc_now(),
            ),
        )
        return cur.lastrowid


def test_plan_part_lookback_42_days_weekly_minutes_cap_and_hidden_excluded():
    day = date(2026, 12, 17)  # Thursday; ISO Monday is 2026-12-14
    athletes.save_profile(1, name="Rider", time_zone="Europe/Madrid")
    athletes.add_value(1, "ftp", 200, "settings", date(2026, 10, 1))

    # Ride 30 days ago (inside 42-day lookback, outside old 14-day lookback): 90 min
    ride_30d = _insert_activity(1, "g-30d", "cycling", (day - timedelta(days=30)).isoformat(), 5400)
    # Ride 45 days ago (outside 42-day lookback, but inside 6-prior-ISO-weeks window if >= 2026-11-02): 40 min
    _insert_activity(1, "g-45d", "cycling", "2026-11-03", 2400)
    # Walk this week: must NOT count in cycling minutes
    _insert_activity(1, "g-walk", "walking", "2026-12-15", 3600)
    # Hidden cycling ride this week: must NOT count
    _insert_activity(1, "g-hidden", "cycling", "2026-12-16", 7200, hidden=1)

    part = _plan_part.plan_part(1, day)
    assert any(r["id"] == ride_30d for r in part["rides"])
    assert "this_week_above_threshold_rides" not in part

    by_week = part["ride_minutes_by_week"]
    assert list(by_week.keys()) == [
        "2026-11-02",
        "2026-11-09",
        "2026-11-16",
        "2026-11-23",
        "2026-11-30",
        "2026-12-07",
        "2026-12-14",
    ]
    assert by_week["2026-11-02"] == 40
    assert by_week["2026-11-16"] == 90  # 2026-11-17 is in ISO week 2026-11-16
    assert by_week["2026-12-14"] == 0
    assert part["max_week_ride_minutes"] == round(1.5 * 90)  # 135

    assert part["above_threshold_rides_by_week"] == {"2026-12-14": 0, "2026-12-21": 0}


def test_max_week_ride_minutes_floor_is_60():
    day = date(2026, 12, 17)
    athletes.save_profile(1, name="Rider", time_zone="Europe/Madrid")
    _insert_activity(1, "g-short", "cycling", "2026-12-15", 1200)  # 20 min -> 1.5x = 30 -> floor 60
    part = _plan_part.plan_part(1, day)
    assert part["max_week_ride_minutes"] == 60


def test_ftp_check_on_off_and_missing_estimate(monkeypatch):
    day = date(2026, 12, 17)
    athletes.save_profile(1, name="Rider", time_zone="Europe/Madrid")
    athletes.add_value(1, "ftp", 250, "settings", date(2026, 10, 1))

    # No estimate -> on is False, from_rides is None
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": None})
    check_none = _plan_part.ftp_check_for(1, day)
    assert check_none == {"on": False, "ftp": 250, "from_rides": None}

    # Estimate 200 W -> 250 > 1.2 * 200 (240) -> on is True
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": {"value": 200, "from": "2026-12-10"}})
    check_on = _plan_part.ftp_check_for(1, day)
    assert check_on == {"on": True, "ftp": 250, "from_rides": 200}

    # Estimate 210 W -> 250 <= 1.2 * 210 (252) -> on is False
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": {"value": 210, "from": "2026-12-10"}})
    check_off = _plan_part.ftp_check_for(1, day)
    assert check_off == {"on": False, "ftp": 250, "from_rides": 210}
    assert activities.list(1) == []
