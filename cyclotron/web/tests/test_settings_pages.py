"""Settings > Your numbers, What your rides show, the figure history chart and Home's status lines (2.0.2)."""

from datetime import date

from cyclotron.athletes import api as athletes
from cyclotron.platform import api as platform
from cyclotron.sync import api as sync
from cyclotron.web import _chart
from cyclotron.web.tests.conftest import post


def test_your_numbers_show_zones_and_save_from_today(signed_in, monkeypatch):
    changed = []
    monkeypatch.setattr(sync, "on_values_changed", lambda athlete_id, day: changed.append(day))
    page = signed_in.get("/settings/numbers").text
    assert "250 W" in page and "185 bpm" in page and "Copy your FTP and max HR into Garmin Connect" in page
    assert "138-187 W" in page and "375 W and up" in page  # Z2 from 55% of 250 W (137.5 up), Z7 from 150%
    assert "170-185 bpm" in page  # HR Z5 from 92% of 185
    assert "55-72%" in page and "Recovery" in page and "Endurance" in page and "VO2 Max" in page
    page = post(signed_in, "/settings/numbers", {"ftp": "260", "ftp_method": "20-minute test"}, "/settings/numbers")
    assert "FTP saved from today" in page.text and "260 W" in page.text and "20-minute test" in page.text
    assert len(changed) == 1  # the rides from today and the trends are worked out again
    page = post(signed_in, "/settings/numbers", {"max_hr": "100"}, "/settings/numbers")
    assert "Must be between" in page.text


def test_rider_page_and_settings_extras(signed_in):
    assert signed_in.get("/settings/rider").status_code == 200
    page = signed_in.get("/settings").text
    assert f"CycloTron Coach {platform.VERSION}" in page
    assert "Test key" not in signed_in.get("/settings/anthropic").text  # no Anthropic key yet
    assert "brief, one section" in signed_in.get("/settings/coach").text
    assert "Personal API Key page" in signed_in.get("/settings/garmin").text


def test_history_chart_has_axes_and_cursor_points(signed_in):
    athletes.add_value(1, "ftp", 270, "settings", date.today())
    page = signed_in.get("/history/ftp?range=all").text
    assert "rchart-y" in page and "data-cursor" in page and "/static/chart.js" in page


def test_chart_axis_values_and_dates():
    assert _chart.nice_ticks(241, 262) == [240, 250, 260, 270]
    chart = _chart.build([(date(2026, 11, 1), 250), (date(2026, 12, 1), 262)], date(2026, 11, 1), date(2026, 12, 11),
                         True, "W")  # fmt: skip
    assert chart["ys"][0] == "265" and chart["ys"][-1] == "245" and len(chart["xs"]) == 5
    assert chart["cursor"][1] == {"x": 0.75, "date": "1 Dec", "value": "262 W"} and len(chart["dots"]) == 2
    assert _chart.build([], date(2026, 1, 1), date(2026, 2, 1), False, "") is None


def test_home_warns_about_missing_numbers(signed_in, monkeypatch):
    page = signed_in.get("/").text
    assert "Not synced yet" in page and "Missing from your numbers" not in page
    monkeypatch.setattr(athletes, "values_on", lambda athlete_id, day: {})
    assert "Missing from your numbers: FTP, max heart rate" in signed_in.get("/").text


def test_activity_rows_follow_v1_and_filter_by_sport():
    from cyclotron.web import _rows

    ride = {"id": 1, "sport": "cycling", "name": "Morning Ride", "distance_m": 4200, "timer_s": 600, "ascent_m": 12,
            "indoor": 0, "np": 125, "status": "Coach note", "local_date": "2026-12-05"}  # fmt: skip
    row = _rows.row(ride)
    assert [f["text"] for f in row["figures"]] == ["4.20 km", "10:00", "25.2 kph", "12 m", "125 W"]
    assert row["sub"] == "Coach note" and row["time"] == "10:00"
    walk = _rows.row({"id": 2, "sport": "walking", "distance_m": 3160, "timer_s": 2232, "local_date": "2026-11-26"})
    assert walk["figures"][2] == {"label": "Avg Pace", "text": "11:46 /km"}  # v1's walk on JP's screen
    assert _rows.in_filter("training", "strength") and _rows.in_filter("swimming", "other")
    assert not _rows.in_filter("cycling", "running")


def test_history_opens_as_a_pop_out_part(signed_in):
    part = signed_in.get("/history/ftp?part=1").text
    assert part.lstrip().startswith("{#") is False and "cal-pop fig-pop" in part and "<html" not in part
    assert "data-pop" in signed_in.get("/").text and "/static/popout.js" in signed_in.get("/").text
    assert signed_in.get("/activities?sport=running").status_code == 200
