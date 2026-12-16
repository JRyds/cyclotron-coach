"""Tests for Item 1: goal figure histories (watts_at_z2, best_5min, best_20min), target lines, and target_value."""

from datetime import datetime, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends
from tests import fit_samples


def _add_ride_on(garmin_id: str, day, data: bytes, label: str | None = None) -> int:
    path = platform.data_path() / f"fit/1/{garmin_id}.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    aid = activities.add_from_fit(1, garmin_id, f"fit/1/{garmin_id}.fit", {})
    with platform.connect() as conn:
        start = f"{day.isoformat()}T08:00:00+00:00"
        conn.execute(
            "UPDATE activities_items SET start_utc = ?, start_local = ?, local_date = ? WHERE id = ?",
            (start, start, day.isoformat(), aid),
        )
    if label:
        activities.set_input(1, aid, label=label)
    analysis.process(1, aid)
    return aid


def test_target_value_clean_save_read_and_existing_goals(signed_in):
    goals = [
        {
            "type": "metric",
            "measure": "ftp",
            "target": "260 W",
            "target_value": 260,
            "by": "2027-06-01",
            "text": "Build FTP",
        },
        {"type": "metric", "measure": "weight", "target": "72.5 kg", "target_value": "72.5", "text": ""},
        {"type": "metric", "measure": "best_5min", "target": "330 W", "text": "No numeric value yet"},
        {"type": "metric", "measure": "ftp", "target": "bad", "target_value": -10, "text": "Negative ignored"},
        {"type": "general", "target": "Ride more", "target_value": 100, "text": "General ignores target_value"},
    ]
    athletes.save_coach_profile(1, {"goals": {"goals": goals}}, "coach", confirmed=True)
    saved = athletes.coach_profile(1)["sections"]["goals"]["goals"]
    assert saved[0]["target_value"] == 260
    assert saved[1]["target_value"] == 72.5
    assert saved[2]["target_value"] is None
    assert saved[3]["target_value"] is None
    assert saved[4]["target_value"] is None


def test_new_goal_histories_points_and_target_line(signed_in):
    today = datetime.now(athletes.zone(1)).date()
    _add_ride_on("g1", today - timedelta(days=10), fit_samples.ride())
    _add_ride_on("g2", today - timedelta(days=2), fit_samples.ride())
    trends.refresh_from(1, today - timedelta(days=10), today)

    # Without numeric target_value: no .ln-goal line
    athletes.save_coach_profile(
        1,
        {"goals": {"goals": [{"type": "metric", "measure": "best_5min", "target": "200 W", "text": ""}]}},
        "coach",
        confirmed=True,
    )
    r_no_line = signed_in.get("/history/best_5min?part=1")
    assert r_no_line.status_code == 200
    assert "150" in r_no_line.text
    assert "ln-goal" not in r_no_line.text

    # With numeric target_value on best_5min and best_20min: .ln-goal appears
    athletes.save_coach_profile(
        1,
        {
            "goals": {
                "goals": [
                    {"type": "metric", "measure": "best_5min", "target": "200 W", "target_value": 200, "text": ""},
                    {"type": "metric", "measure": "best_20min", "target": "190 W", "target_value": 190, "text": ""},
                ]
            }
        },
        "coach",
        confirmed=True,
    )
    r5 = signed_in.get("/history/best_5min?part=1")
    r20 = signed_in.get("/history/best_20min?part=1")
    assert r5.status_code == 200 and "ln-goal" in r5.text and "200 W" in r5.text
    assert r20.status_code == 200 and "ln-goal" in r20.text and "190 W" in r20.text


def test_watts_at_z2_baseline_rule_and_overridden_hr(signed_in):
    today = datetime.now(athletes.zone(1)).date()
    # 2 recent rides only (fewer than 6 complete weeks and 5 rides -> no baseline percentage)
    _add_ride_on("e1", today - timedelta(days=10), fit_samples.ride())
    _add_ride_on("e2", today - timedelta(days=2), fit_samples.ride())
    athletes.set_ride_setting(1, "set_hr", 120, today - timedelta(days=15))
    trends.refresh_from(1, today - timedelta(days=15), today)

    athletes.save_coach_profile(
        1,
        {
            "goals": {
                "goals": [
                    {"type": "metric", "measure": "watts_at_z2", "target": "180 W", "target_value": 180, "text": ""}
                ]
            }
        },
        "coach",
        confirmed=True,
    )
    r = signed_in.get("/history/watts_at_z2?part=1")
    assert r.status_code == 200
    assert "ln-goal" in r.text and "180 W" in r.text
    assert "Using your set heart rate (120 bpm)" in r.text
    assert "% watts change" not in r.text
