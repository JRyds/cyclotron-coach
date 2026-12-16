"""End-to-end and helper tests for Milestone 1: diary calendar (Month, Week, Day pop-up)."""

from datetime import date

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.health import api as health
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends
from cyclotron.web import _calendar_view as cv
from tests import fit_samples


def _add_fit(garmin_id: str, data: bytes, summary: dict) -> int:
    rel = f"fit/1/{garmin_id}.fit"
    path = platform.data_path() / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    aid = activities.add_from_fit(1, garmin_id, rel, summary)
    analysis.process(1, aid)
    return aid


def test_calendar_requires_login(client):
    assert client.get("/calendar", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/calendar/day/2026-12-11", follow_redirects=False).headers["location"] == "/login"


def test_empty_calendar_and_menu_link(signed_in):
    page = signed_in.get("/calendar")
    assert page.status_code == 200
    assert 'href="/calendar"' in page.text
    assert (
        page.text.index('href="/activities"') < page.text.index('href="/calendar"') < page.text.index('href="/coach"')
    )
    assert "Month Totals" in page.text
    assert "Calories" not in page.text
    # No stored history yet: Prev is disabled at today's month, Next is open to future months (M2)
    assert page.text.count("cal-step-off") == 1
    assert '<span class="cal-step cal-step-off" aria-disabled="true" aria-label="Previous month">' in page.text
    week = signed_in.get("/calendar?view=week")
    assert week.status_code == 200 and "Week Totals" in week.text and "Weekly Totals" not in week.text


def test_month_and_week_show_activities_power_health_weight_and_totals(signed_in):
    ride_id = _add_fit("r1", fit_samples.ride(), {"activityName": "Threshold Loop"})
    run_id = _add_fit("w1", fit_samples.run(), {"activityName": "Evening Run"})
    hidden_id = _add_fit("r2", fit_samples.ride(), {"activityName": "Secret Spin"})
    activities.hide(1, hidden_id, True)

    ride_row = activities.get(1, ride_id)
    run_row = activities.get(1, run_id)
    ride_day = date.fromisoformat(ride_row["local_date"])
    run_day = date.fromisoformat(run_row["local_date"])

    health.save_day(
        1,
        ride_day,
        {
            "summary": {"restingHeartRate": 51, "totalSteps": 8420},
            "hrv": {"lastNightAvg": 67},
            "sleep": {"sleepTimeSeconds": 26400, "avgHeartRate": 54, "averageRespirationValue": 14.5},
        },
    )
    athletes.add_value(1, "weight", 73.65, "weigh_in", ride_day)
    trends.refresh_from(1, min(ride_day, run_day), today=ride_day)

    month = signed_in.get(f"/calendar?view=month&date={ride_day.isoformat()}")
    assert month.status_code == 200
    assert f'/activities/{ride_id}?from=calendar"' in month.text
    assert 'title="Threshold Loop"' in month.text
    assert 'title="Evening Run"' in month.text
    assert "Secret Spin" not in month.text
    # Grid stays clean: no morning health on Month/Week cells, no "Weigh-in" label, no visible activity title
    assert "51 bpm" not in month.text
    assert "73.7 kg" in month.text  # half-up rounding on 73.65
    assert '<span class="cal-detail">Weigh-in</span>' not in month.text
    assert "W</span>" in month.text
    assert "NP " not in month.text  # ride card omits NP prefix
    assert "Calories" not in month.text
    assert f"/calendar/day/{ride_day.isoformat()}" in month.text

    week = signed_in.get(f"/calendar?view=week&date={ride_day.isoformat()}")
    assert week.status_code == 200
    assert "51 bpm" not in week.text
    assert "73.7 kg" in week.text and 'title="Evening Run"' in week.text


def test_filter_and_weekly_totals_persist_in_session(signed_in):
    ride_id = _add_fit("r10", fit_samples.ride(), {"activityName": "Morning Ride"})
    ride_day = date.fromisoformat(activities.get(1, ride_id)["local_date"])
    health.save_day(1, ride_day, {"summary": {"restingHeartRate": 50}})
    athletes.add_value(1, "weight", 74.0, "weigh_in", ride_day)

    # Hide Weigh-ins while keeping Cycling
    filtered = signed_in.get(f"/calendar?view=month&date={ride_day.isoformat()}&filter=1&show=sport:cycling")
    assert filtered.status_code == 200
    assert 'title="Morning Ride"' in filtered.text
    assert "74.0 kg" not in filtered.text

    # Reopening without filter=1 keeps session preference
    again = signed_in.get(f"/calendar?view=month&date={ride_day.isoformat()}")
    assert 'title="Morning Ride"' in again.text and "74.0 kg" not in again.text

    # Turn off Weekly Totals column
    no_weekly = signed_in.get(f"/calendar?view=month&date={ride_day.isoformat()}&pick=1")
    assert "cal-weekly" not in no_weekly.text
    assert "cal-weekly" not in signed_in.get(f"/calendar?view=month&date={ride_day.isoformat()}").text


def test_prev_next_bounds_stop_at_earliest_history_and_today(signed_in):
    older = date(2026, 2, 10)
    health.save_day(1, older, {"summary": {"restingHeartRate": 52}})

    # At today's month: Prev enabled, Next also enabled (M2 opens calendar to future dates up to 2100)
    now_page = signed_in.get("/calendar")
    assert 'aria-label="Previous month"' in now_page.text
    assert 'aria-label="Next month"' in now_page.text
    assert '<a class="cal-step" href="/calendar?' in now_page.text
    assert "cal-step-off" not in now_page.text

    # At earliest month (Feb 2026): Prev disabled, Next enabled
    old_page = signed_in.get("/calendar?view=month&date=2026-02-10")
    assert '<span class="cal-step cal-step-off" aria-disabled="true" aria-label="Previous month">' in old_page.text
    assert 'aria-label="Next month"' in old_page.text
    assert '<a class="cal-step" href="/calendar?view=month&amp;date=2026-03-01"' in old_page.text


def test_day_popup_full_page_overlay_and_empty_state(signed_in):
    ride_id = _add_fit("r20", fit_samples.ride(), {"activityName": "Hill Repeats"})
    ride_day = date.fromisoformat(activities.get(1, ride_id)["local_date"])
    health.save_day(
        1,
        ride_day,
        {
            "summary": {"restingHeartRate": 49, "totalSteps": 9100},
            "hrv": {"lastNightAvg": 72},
            "sleep": {"sleepTimeSeconds": 27000, "avgHeartRate": 52, "averageRespirationValue": 13.8},
        },
    )
    athletes.add_value(1, "weight", 72.4, "weigh_in", ride_day)
    trends.refresh_from(1, ride_day, today=ride_day)

    # Full page (no JS)
    full = signed_in.get(f"/calendar/day/{ride_day.isoformat()}?back=/calendar?view=month")
    assert full.status_code == 200
    assert "<!DOCTYPE html>" in full.text
    assert cv.long_day(ride_day) in full.text
    for expected in ("Morning health", "49 bpm", "72 ms", "7h 30m", "72.4 kg", "9,100", "Daily load", "Fitness",
                     "Hill Repeats", "Normalised Power:", f'/activities/{ride_id}?from=calendar"'):  # fmt: skip
        assert expected in full.text

    # Overlay fragment (part=1 for popout.js)
    frag = signed_in.get(f"/calendar/day/{ride_day.isoformat()}?part=1")
    assert frag.status_code == 200
    assert "<!DOCTYPE html>" not in frag.text
    assert 'class="cal-pop pop-day"' in frag.text
    assert '<button type="button" class="icon-button pop-close"' in frag.text

    # Empty day uses dashes, never zero
    empty_day = date(2025, 1, 15)
    empty = signed_in.get(f"/calendar/day/{empty_day.isoformat()}?back=//evil.example")
    assert empty.status_code == 200
    assert "No activities recorded." in empty.text
    assert "—" in empty.text
    assert 'href="/calendar"' in empty.text and "evil.example" not in empty.text

    # Invalid dates return 404
    assert signed_in.get("/calendar/day/not-a-date").status_code == 404
    assert signed_in.get("/calendar/day/1999-01-01").status_code == 404


def test_calendar_view_date_helpers():
    assert cv.sport_key("training", "strength_training") == "strength_training"
    assert cv.sport_key("training", "generic") == "training"
    assert cv.sport_name("strength_training") == "Strength"
    assert cv.title("month", date(2026, 12, 11)) == "December 2026"
    assert cv.title("week", date(2026, 12, 11)) == "7 – 13 December 2026"
    assert cv.title("week", date(2026, 12, 31)) == "28 Dec 2026 – 3 Jan 2027"
    assert cv.step("month", date(2026, 1, 15), -1) == date(2025, 12, 1)
    assert cv.step("month", date(2026, 12, 15), 1) == date(2027, 1, 1)
    assert cv.long_day(date(2026, 12, 11)) == "Friday 11 December 2026"
    assert cv.Day(day=date(2026, 12, 11), in_period=True, today=False, trimp=118.4).trimp_value == "118"
    assert cv.Day(day=date(2026, 12, 11), in_period=True, today=False, trimp=118.4).trimp_text == "TRIMP 118"
    assert cv.Day(day=date(2026, 12, 11), in_period=True, today=False, trimp=0.0).trimp_text == ""
