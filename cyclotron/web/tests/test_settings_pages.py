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
    assert "167-185 bpm" in page  # HR Z5 from 90% of 185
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
