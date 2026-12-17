"""Tests for Part D plan inputs: 42-day lookback, weekly ride minutes/cap, above-threshold by week, ftp_check."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.coach import _plan_part
from cyclotron.trends import api as trends


def _make_item(aid: int, sport: str, local_date: str, timer_s: float, hidden: int = 0) -> dict:
    return {
        "id": aid,
        "athlete_id": 1,
        "sport": sport,
        "local_date": local_date,
        "timer_s": timer_s,
        "hidden": hidden,
    }


def test_plan_part_lookback_42_days_weekly_minutes_cap_and_hidden_excluded(monkeypatch):
    day = date(2026, 12, 17)  # Thursday; ISO Monday is 2026-12-14
    athletes.save_profile(1, name="Rider", time_zone="Europe/Madrid")
    athletes.add_value(1, "ftp", 200, "settings", date(2026, 10, 1))

    items = [
        # Ride 30 days ago (inside 42-day lookback, outside old 14-day lookback): 90 min
        _make_item(101, "cycling", (day - timedelta(days=30)).isoformat(), 5400),
        # Ride 45 days ago (outside 42-day lookback, inside 6-prior-ISO-weeks window): 40 min
        _make_item(102, "cycling", "2026-11-03", 2400),
        # Walk this week: must NOT count in cycling minutes
        _make_item(103, "walking", "2026-12-15", 3600),
        # Hidden cycling ride this week: must NOT count
        _make_item(104, "cycling", "2026-12-16", 7200, hidden=1),
    ]

    def fake_list(athlete_id: int, start: str | None = None, end: str | None = None, hidden: bool = False):
        return [
            a
            for a in items
            if (hidden or not a["hidden"])
            and (start is None or a["local_date"] >= start)
            and (end is None or a["local_date"] <= end)
        ]

    monkeypatch.setattr(activities, "list", fake_list)

    part = _plan_part.plan_part(1, day)
    assert any(r["id"] == 101 for r in part["rides"])
    assert not any(r["id"] == 102 for r in part["rides"])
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


def test_max_week_ride_minutes_floor_is_60(monkeypatch):
    day = date(2026, 12, 17)
    athletes.save_profile(1, name="Rider", time_zone="Europe/Madrid")
    monkeypatch.setattr(
        activities,
        "list",
        lambda athlete_id, start=None, end=None, hidden=False: [_make_item(201, "cycling", "2026-12-15", 1200)],
    )
    part = _plan_part.plan_part(1, day)
    assert part["max_week_ride_minutes"] == 60


def test_ftp_check_on_off_and_missing_estimate(monkeypatch):
    day = date(2026, 12, 17)
    athletes.save_profile(1, name="Rider", time_zone="Europe/Madrid")
    athletes.add_value(1, "ftp", 250, "settings", date(2026, 10, 1))

    # No estimate -> on is False, from_rides is None
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": None})
    assert _plan_part.ftp_check_for(1, day) == {"on": False, "ftp": 250, "from_rides": None}

    # Estimate 200 W -> 250 > 1.2 * 200 (240) -> on is True
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": {"value": 200, "from": "2026-12-10"}})
    assert _plan_part.ftp_check_for(1, day) == {"on": True, "ftp": 250, "from_rides": 200}

    # Estimate 210 W -> 250 <= 1.2 * 210 (252) -> on is False
    monkeypatch.setattr(trends, "day", lambda aid, d: {"estimated_ftp": {"value": 210, "from": "2026-12-10"}})
    assert _plan_part.ftp_check_for(1, day) == {"on": False, "ftp": 250, "from_rides": 210}
