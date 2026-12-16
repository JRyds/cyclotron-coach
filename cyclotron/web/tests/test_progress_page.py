"""Tests for Item 4: /progress page, menu order, /settings/rider redirect, goals, YTD, records, and Aerobic rows."""

import re
from datetime import date, datetime, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.dataprofile import api as dataprofile
from cyclotron.platform import api as platform
from cyclotron.science import api as science
from cyclotron.web._rider import duration
from tests import fit_samples


def _add_activity(gid: str, day: date, data: bytes, dist_m: float = 20000, ascent_m: float = 200) -> int:
    p = platform.data_path() / f"fit/1/{gid}.fit"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    aid = activities.add_from_fit(1, gid, f"fit/1/{gid}.fit", {})
    with platform.connect() as conn:
        start = f"{day.isoformat()}T08:00:00+00:00"
        conn.execute(
            "UPDATE activities_items SET start_utc=?, start_local=?, local_date=?, distance_m=?, ascent_m=? WHERE id=?",
            (start, start, day.isoformat(), dist_m, ascent_m, aid),
        )
    analysis.process(1, aid)
    return aid


def test_progress_no_data_menu_order_and_settings_redirect(signed_in):
    # Redirect /settings/rider -> /progress#rider-data
    redir = signed_in.get("/settings/rider", follow_redirects=False)
    assert redir.status_code in (302, 303, 307)
    assert redir.headers["location"] == "/progress#rider-data"

    # Settings loses "What your rides show" row
    settings_html = signed_in.get("/settings").text
    assert "What your rides show" not in settings_html

    # /progress renders with no data
    page = signed_in.get("/progress")
    assert page.status_code == 200
    html = page.text
    assert "No goals set yet. Tell the coach what you are aiming for." in html
    assert 'href="/coach">Edit goals</a>' in html
    assert "4-week riding" in html
    assert "break" not in html.lower()

    # Menu order: Home, Activities, Calendar, Progress, Coach, Settings
    drawer = re.search(r'<nav class="drawer".*?</nav>', html, flags=re.S).group(0)
    labels = re.findall(r"<a [^>]*>([^<]+)</a>", drawer)
    assert labels == ["Home", "Activities", "Calendar", "Progress", "Coach", "Settings"]


def test_progress_goals_variety_weight_direction_and_other_goal(signed_in):
    today = datetime.now(athletes.zone(1)).date()
    athletes.add_value(1, "weight", 75.0, "settings", today - timedelta(days=1))
    goals = [
        {"type": "metric", "measure": "ftp", "target": "265 W", "target_value": 265, "by": "2027-06-01", "text": ""},
        {"type": "metric", "measure": "weight", "target": "72 kg", "target_value": 72, "text": ""},
        {"type": "metric", "measure": "weight", "target": "78 kg", "target_value": 78, "text": ""},
        {"type": "metric", "measure": "best_5min", "target": "320 W", "text": "No number"},
        {"type": "metric", "measure": "other", "target": "Climb smoother", "text": "Stay seated on 6%"},
        {
            "type": "event",
            "target": "Spring Sportive",
            "by": (today + timedelta(days=70)).isoformat(),
            "text": "120 km",
        },
        {"type": "general", "target": "Enjoy weekends", "text": "Ride with friends"},
    ]
    athletes.save_coach_profile(1, {"goals": {"goals": goals}}, "coach", confirmed=True)
    html = signed_in.get("/progress").text
    assert "15 W to go" in html  # setup FTP is 250, target 265
    assert "3.0 kg above target" in html  # 75 vs 72
    assert "3.0 kg below target" in html  # 75 vs 78
    assert 'href="/history/best_5min"' in html
    assert 'href="/history/other"' not in html and "Stay seated on 6%" in html
    assert "Spring Sportive" in html and "/calendar?view=month&amp;date=" in html
    assert "Enjoy weekends" in html


def test_progress_with_plan_ytd_since_21_durations_and_aerobic_rows(signed_in, monkeypatch):
    today = datetime.now(athletes.zone(1)).date()
    this_monday = today - timedelta(days=today.weekday())
    plan_day = this_monday - timedelta(days=10)
    ride_day = today - timedelta(days=3)

    _add_activity("p1", plan_day, fit_samples.ride(), dist_m=30000, ascent_m=400)
    _add_activity("p2", ride_day, fit_samples.ride(), dist_m=45000, ascent_m=600)
    _add_activity("w1", ride_day, fit_samples.walk_outdoors(), dist_m=5000, ascent_m=50)

    # Plan one matched session and one unmatched session in the last 4 full weeks
    w = calendar.Workout(
        name="Endurance",
        intent="steady",
        items=[calendar.Step(type="active", duration_kind="time", duration_s=1800)],
    )
    wid = calendar.save_workout(1, None, w, today)
    s1 = calendar.schedule(1, wid, plan_day, today)
    calendar.schedule(1, wid, plan_day + timedelta(days=2), today)
    calendar.match_by_hand(1, s1, 1)

    # Inject Z2 block EF and latest durability into dataprofile to verify both new Aerobic rows
    real_dp = dataprofile.build(1, today)
    real_dp["aerobic"]["z2_block_ef_6w"] = 1.42
    real_dp["aerobic"]["z2_blocks_6w_n"] = 7
    real_dp["aerobic"]["durability_latest"] = {"date": ride_day.isoformat(), "min20": 214, "min5": 240}
    real_dp["aerobic"]["ef_6w"] = 1.38
    real_dp["aerobic"]["watts_at_set_hr"] = 185
    real_dp["aerobic"]["set_hr"] = 138
    real_dp["aerobic"]["drift_6w"] = 2.4
    monkeypatch.setattr(dataprofile, "get", lambda a, d: real_dp)

    html = signed_in.get("/progress").text
    assert "4-week plan consistency" in html
    assert "1 / 2" in html and "50% of planned" in html
    assert "break" not in html.lower()

    # YTD per sport and "since" date when history starts after 1 Jan
    assert "Cycling" in html and "Walking" in html
    if plan_day > date(today.year, 1, 1):
        assert "(since " in html

    # All time header text and all 21 durations in order
    assert "since your first stored day" in html
    assert "(best real watts)" in html
    positions = [html.find(f"<td>{duration(s)}</td>") for s in science.BEST_EFFORT_SECONDS]
    assert all(p > 0 for p in positions)
    assert positions == sorted(positions)

    # Aerobic panel has both new rows, and only figures with histories are linked
    assert "Z2 block EF (6 weeks)" in html and "1.42" in html and "7 blocks" in html
    assert "Latest durability" in html and 'href="/history/durability">214 W</a>' in html and "10 kJ/kg" in html
    assert 'href="/history/ef">1.38</a>' in html
    assert 'href="/history/ftp">' in html
    # Non-clickable figures in Aerobic must not be wrapped in history links
    assert 'href="/history/watts_at_set_hr"' not in html
    assert 'href="/history/drift"' not in html
    assert 'href="/history/z2_block_ef"' not in html
    assert "(easier week)" not in html and "(20-min test)" not in html
