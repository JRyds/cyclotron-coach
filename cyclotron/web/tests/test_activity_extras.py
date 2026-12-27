"""The seven Activity page extras (docs/gemini/task-activity-page-extras.md), one test group per item."""

import json
import re
from datetime import date

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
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
    for words in (
        "Bench Press",
        "Sit-up",
        "Push-up",
        "Not identified",
        "40 kg",
        "Bodyweight",
        "Exercises as the watch named them",
    ):
        assert words in page, words
    assert ">Rest<" not in page and ">Volume<" not in page


def test_sets_use_the_subtype_name_bodyweight_and_a_dash(signed_in):
    page = signed_in.get(f"/activities/{_add('c2', fit_samples.strength_named_exercises())}").text
    assert "Barbell Deadlift" in page and "60 kg" in page
    assert (
        "Bodyweight" in page and "–" in page
    )  # squat is a bodyweight exercise at 0 kg; row and the first deadlift are not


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


# (f) kJ/kg before in Efforts, temperature on Z2 blocks
def _bundle(weight):
    effort = {"start_s": 600, "duration_s": 300, "avg_power_w": 250, "kj_before": 150.0, "kind": "threshold"}
    return {
        "cycling": {
            "weight_used_kg": weight,
            "efforts": [effort],
            "z2_blocks": [{"start_s": 100, "duration_s": 1500, "avg_power_w": 140, "avg_hr_bpm": 120}],
            "steady_blocks": [{"start_s": 100, "duration_s": 1500, "level": "z2", "temperature_c": 17.6}],
        }
    }


def test_kj_per_kg_uses_the_weight_and_keeps_work_before_kj():
    from cyclotron.web import _ride_tables

    row = _ride_tables.efforts(_bundle(75.0))["list"][0]
    assert row["kj"] == 150 and row["kj_kg"] == "2.00"


def test_kj_per_kg_is_blank_without_a_weigh_in():
    from cyclotron.web import _ride_tables

    row = _ride_tables.efforts(_bundle(None))["list"][0]
    assert row["kj"] == 150 and row["kj_kg"] == ""


def test_z2_block_temperature_comes_from_its_steady_block():
    from cyclotron.web import _ride_tables

    assert _ride_tables.efforts(_bundle(75.0))["z2"][0]["temp"] == 18
    no_temp = _bundle(75.0)
    no_temp["cycling"]["steady_blocks"][0]["temperature_c"] = None
    assert _ride_tables.efforts(no_temp)["z2"][0]["temp"] == ""


def test_efforts_page_has_the_new_columns(signed_in):
    power = [120] * 600 + [280] * 600 + [120] * 600  # a 10 minute effort above the FTP of 250 W
    page = signed_in.get(f"/activities/{_add('f1', fit_samples.ride_from(power, [140] * 1800))}").text
    assert 'aria-label="Efforts"' in page and "kJ/kg before" in page and "Work before" in page


# (a) Watts-per-kg switch
def test_w_per_kg_is_on_when_there_is_a_weight_and_figures_carry_both_units(signed_in):
    athletes.add_value(1, "weight", 72.0, "weigh_in", date(2026, 1, 1))
    page = signed_in.get(f"/activities/{_add('a1', fit_samples.ride())}").text
    assert 'data-value="wkg">W/kg</button>' in page and "No weight from Garmin" not in page
    assert re.search(
        r'<span class="sw" data-switch="power" data-alt="\d\.\d\d W/kg">\d+ W</span>', page
    )  # a Stats figure
    assert re.search(r'<span class="sw" data-switch="power" data-alt="\d\.\d\d">\d+</span>', page)  # the headline NP
    assert 'data-switch="power" data-alt="W/kg">W</span>' in page  # its unit


def test_before_the_first_weigh_in_the_switch_stays_and_says_no_weight(signed_in):
    page = signed_in.get(f"/activities/{_add('a2', fit_samples.ride())}").text
    assert 'data-value="wkg" disabled>W/kg</button>' in page and "No weight from Garmin" in page
    assert 'data-switch="power"' not in page.split('id="ride-tabs"')[0].replace(
        'data-unit-switch="power"', ""
    )  # no W/kg figures


def test_w_per_kg_follows_the_weight_on_the_ride_day(signed_in):
    athletes.add_value(1, "weight", 80.0, "weigh_in", date(2026, 1, 1))
    athletes.add_value(1, "weight", 70.0, "weigh_in", date(2026, 2, 1))  # after the ride: not used
    page = signed_in.get(f"/activities/{_add('a3', fit_samples.ride())}").text
    best20 = re.search(r'data-alt="([\d.]+) W/kg">(\d+) W</span></dd>', page)
    assert best20 and abs(float(best20.group(1)) - int(best20.group(2)) / 80.0) < 0.006


# (b) Zones on the chart and route
def test_zone_limits_and_the_zones_buttons_reach_the_page(signed_in):
    page = signed_in.get(f"/activities/{_add('b1', fit_samples.ride())}").text
    assert page.count('data-value="zones">Zones</button>') == 2  # chart settings only (power and heart rate), not Stats
    assert (
        'data-value="zones"' not in page.split('id="chart-controls"')[1].split("</details>", 1)[1]
    )  # none below the settings
    assert "Zones colours the line by zone." not in page  # JP 16 Dec: the note is not needed
    settings = page.split('id="chart-controls"')[1].split("</details>", 1)[0]
    # Chart settings: only W | Zones and bpm | Zones; the units (W/kg, % max) are Stats-only and the two never share a switch
    assert 'data-chart-switch="power"' in settings and 'data-chart-switch="hr"' in settings
    assert "data-unit-switch" not in settings and "W/kg" not in settings and "% max" not in settings
    assert 'data-unit-switch="power"' in page and 'data-unit-switch="hr"' in page
    assert "data-chart-switch" not in page.split('id="chart-controls"')[1].split("</details>", 1)[1]
    data = json.loads(re.search(r'id="ride-data">(.*?)</script>', page, re.S).group(1))
    assert data["power_starts"] == [138, 188, 225, 263, 300, 375]  # 55, 75, 90, 105, 120, 150 % of the FTP of 250
    assert data["hr_floors"] == [102, 133, 152, 161, 170, 185]  # 55/72/82/87/92 % of the max HR of 185, then the max
    assert 'id="map-legend"' in page


def test_no_zones_option_without_an_ftp_or_max_hr():
    from cyclotron.web import _ride_chart

    streams = {"power_w": [150] * 60, "heart_rate_bpm": [120] * 60}
    chart = _ride_chart.build(streams, None, True, None, None)
    assert chart["switches"]["power"]["zones"] is False and chart["switches"]["hr"] is None
    assert chart["data"]["power_starts"] is None and chart["data"]["hr_floors"] is None
    with_both = _ride_chart.build(streams, 70.0, True, 200, 180)
    assert with_both["switches"]["power"] == {
        "kind": "power",
        "weight": True,
        "zones": True,
        "pct": False,
        "no_weight": "No weight from Garmin",
    }
    assert with_both["switches"]["hr"]["zones"] is True


def test_bodyweight_is_only_for_catalogue_exercises_with_no_load():
    from cyclotron.web import _ride_sets

    assert _ride_sets.is_bodyweight("push_up", None) and _ride_sets.is_bodyweight("sit_up", None)
    assert not _ride_sets.is_bodyweight(None, None) and not _ride_sets.is_bodyweight("bench_press", None)
    part = {"sets_json": [{"set_type": 1, "category": 0, "weight_kg": 0.0, "repetitions": 5, "duration_s": 30}]}
    assert _ride_sets.build(part)["sets"][0]["weight"] == "–"  # bench press with no load is not bodyweight


# Heart rate % of max switch (JP, 15 Dec: Gemini's draft section 3)
def test_heart_rate_figures_carry_percent_of_the_max_hr_in_force(signed_in):
    page = signed_in.get(f"/activities/{_add('h1', fit_samples.ride())}").text
    assert 'data-value="pct">% max</button>' in page
    assert re.search(r'<span class="sw" data-switch="hr" data-alt="\d+% of max">\d+ bpm</span>', page)  # Stats Avg HR
    avg = re.search(r'data-alt="(\d+)% of max">(\d+) bpm</span>', page)
    assert int(avg.group(1)) == round(int(avg.group(2)) / 185 * 100)  # the max HR of 185 set at sign-up


def test_no_percent_option_or_alt_without_a_max_hr():
    from cyclotron.web import _ride_tables, _ride_units

    assert _ride_units.hr_text(140, None) == "140 bpm" and _ride_units.hr_unit(None) == "bpm"
    assert _ride_units.hr_text(None, 185) is None
    bundle = {"session": {"avg_heart_rate_bpm": 140}, "hr": {}, "cycling": {}}
    (group,) = [g for g in _ride_tables.stats({"sport": "cycling"}, bundle)[0] if g["title"] == "Heart Rate"]
    assert group["figures"][0] == ("Avg HR", "140 bpm")


def test_laps_hr_column_switches_to_percent_of_max():
    from cyclotron.web import _ride_tables

    part = {
        "laps_json": [
            {"total_timer_time_s": 600, "avg_heart_rate_bpm": 150},
            {"total_timer_time_s": 600, "avg_heart_rate_bpm": 160},
        ]
    }
    laps = _ride_tables.laps(
        part, {"timer_s": 1200, "distance_m": None}, {"hr": {"max_hr_used_bpm": 200}, "session": {}}
    )
    assert 'data-alt="% of max">bpm</span>' in str(laps["columns"][-1][1])
    assert 'data-alt="75"' in str(laps["rows"][0][-1])


# The Calendar back link survives a save
def _save(client, aid: int, referer: str):
    token = re.search(r'name="csrf_token" value="([^"]+)"', client.get(f"/activities/{aid}").text).group(1)
    return client.post(f"/activities/{aid}/input", data={"csrf_token": token, "notes": "ok"},
                       headers={"referer": referer}, follow_redirects=False)  # fmt: skip


def test_saving_keeps_the_calendar_back_link(signed_in):
    aid = _add("k1", fit_samples.ride())
    assert (
        _save(signed_in, aid, f"http://testserver/activities/{aid}?from=calendar").headers["location"]
        == f"/activities/{aid}?from=calendar"
    )
    assert _save(signed_in, aid, f"http://testserver/activities/{aid}").headers["location"] == f"/activities/{aid}"
    assert _save(signed_in, aid, "").headers["location"] == f"/activities/{aid}"
    assert _save(signed_in, aid, "http://x/activities/1?from=other").headers["location"] == f"/activities/{aid}"


# (g) Climbed (m) in Efforts
def test_efforts_row_has_the_stored_climbed_metres_or_blank():
    from cyclotron.web import _ride_tables

    with_gain = _bundle(75.0)
    with_gain["cycling"]["efforts"][0]["climbed_m"] = 41.6
    assert _ride_tables.efforts(with_gain)["list"][0]["climbed"] == 42
    zero = _bundle(75.0)
    zero["cycling"]["efforts"][0]["climbed_m"] = 0.0
    assert _ride_tables.efforts(zero)["list"][0]["climbed"] == 0  # flat is 0, not blank
    assert _ride_tables.efforts(_bundle(75.0))["list"][0]["climbed"] == ""  # not stored on an older ride: blank
    missing = _bundle(75.0)
    missing["cycling"]["efforts"][0]["climbed_m"] = None
    assert _ride_tables.efforts(missing)["list"][0]["climbed"] == ""


def test_efforts_table_shows_a_climbed_column(signed_in):
    power = [120] * 600 + [280] * 600 + [120] * 600  # the same 10 minute effort as in the page test above
    page = signed_in.get(f"/activities/{_add('g1', fit_samples.ride_from(power, [140] * 1800))}").text
    efforts = page.split('aria-label="Efforts"')[1].split("</table>")[0]
    assert 'Climbed<span class="th-unit">m</span>' in efforts
    header = efforts.split("</thead>")[0]
    assert header.index("Time</th>") < header.index("Climbed") < header.index("Power<span")
