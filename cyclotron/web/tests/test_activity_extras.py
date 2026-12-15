"""The seven Activity page extras (docs/gemini/task-activity-page-extras.md), one test group per item."""

import re

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.platform import api as platform
from tests import fit_samples


def _add(garmin_id: str, data: bytes) -> int:
    path = platform.data_path() / f"fit/1/{garmin_id}.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    aid = activities.add_from_fit(1, garmin_id, f"fit/1/{garmin_id}.fit", {})
    analysis.process(1, aid)
    return aid


def _back(page: str) -> tuple[str, str]:
    found = re.search(r'<a class="back-link" href="([^"]+)">(?:<svg.*?</svg>)?([^<]+)</a>', page, re.S)
    return found.group(1).replace("&amp;", "&"), found.group(2)


# (e) Calendar back link
def test_back_link_says_calendar_when_opened_from_the_calendar(signed_in):
    aid = _add("e1", fit_samples.ride())
    assert _back(signed_in.get(f"/activities/{aid}").text) == ("/activities", "Activities")
    href, label = _back(signed_in.get(f"/activities/{aid}?from=calendar").text)
    assert label == "Calendar" and href.startswith("/calendar?view=month&date=")
    assert _back(signed_in.get(f"/activities/{aid}?from=elsewhere").text) == ("/activities", "Activities")


# (d) Left/right pedal balance
def test_lr_balance_shows_when_recorded_and_is_blank_when_not(signed_in):
    aid = _add("d1", fit_samples.ride())  # recorded as 51 % right
    assert "L/R Balance" in signed_in.get(f"/activities/{aid}").text
    assert "49% L / 51% R" in signed_in.get(f"/activities/{aid}").text
    plain = _add("d2", fit_samples.ride_from([150] * 600, [120] * 600))  # no balance in this file
    assert "L/R Balance" not in signed_in.get(f"/activities/{plain}").text


# (c) Strength Sets tab
def test_strength_activity_has_a_sets_tab_with_exercises_and_no_rest_or_volume(signed_in):
    page = signed_in.get(f"/activities/{_add('c1', fit_samples.strength_session())}").text
    assert 'id="tab-sets"' in page
    for words in ("Bench Press", "Sit-up", "Push-up", "Not identified", "40 kg", "Exercises as the watch named them"):
        assert words in page, words
    assert ">Rest<" not in page and ">Volume<" not in page


def test_sets_use_the_subtype_name_and_a_dash_for_no_weight(signed_in):
    page = signed_in.get(f"/activities/{_add('c2', fit_samples.strength_named_exercises())}").text
    assert "Barbell Deadlift" in page and "60 kg" in page and "–" in page


def test_rides_and_sessions_without_sets_have_no_sets_tab(signed_in):
    assert 'id="tab-sets"' not in signed_in.get(f"/activities/{_add('c3', fit_samples.ride())}").text


# (g) Power, % FTP and heart rate on each climb
def test_climbs_table_shows_power_ftp_and_hr(signed_in):
    page = signed_in.get(f"/activities/{_add('g1', fit_samples.hilly_ride())}").text
    assert "<td>160</td><td>64</td><td>146</td>" in page
    assert (
        '<th scope="col">Power<span class="th-unit">W</span></th><th scope="col">FTP<span class="th-unit">%</span></th>'
        in page
    )


def test_a_climb_with_no_power_or_hr_has_blank_cells():
    from cyclotron.web import _ride_tables

    bundle = {"cycling": {"climbs": [{"start_s": 0, "end_s": 60, "gain_m": 10, "grade_pct": 5.0, "length_m": 200}]}}
    (row,) = _ride_tables.efforts(bundle)["climbs"]
    assert (row["power"], row["pct_ftp"], row["hr"]) == ("", "", "")
