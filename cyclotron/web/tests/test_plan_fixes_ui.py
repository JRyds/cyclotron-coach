"""Tests for Part F: week lines, step list under chart, zone bar heights, hatched no-target, plain names,
compact Calendar band, and planned time excluding missed sessions."""

from datetime import date

from cyclotron.calendar import api as calendar
from cyclotron.web import _calendar_plan as cp, _workout_chart as wchart
from tools import seed_plan_card


def test_bar_heights_by_zone_and_hatched_no_target():
    w = calendar.Workout(
        name="Zones",
        items=[
            calendar.Step(
                type="warmup",
                duration_kind="time",
                duration_s=300,
                target=calendar.Target(kind="power_pct_ftp", low_pct=45, high_pct=55),
            ),
            calendar.Step(
                type="active",
                duration_kind="time",
                duration_s=300,
                target=calendar.Target(kind="power_pct_ftp", low_pct=55, high_pct=65),
            ),
            calendar.Step(
                type="recover",
                duration_kind="time",
                duration_s=300,
                target=calendar.Target(kind="open"),
            ),
            calendar.Step(
                type="active",
                duration_kind="time",
                duration_s=300,
                target=calendar.Target(kind="hr_pct_max", low_pct=70, high_pct=80),
            ),
        ],
    )
    bars = calendar.chart(w)
    # 45-55% (mid 50 -> Z1 = 1/7 = 14.3%) vs 55-65% (mid 60 -> Z2 = 2/7 = 28.6%) differ by one zone level
    assert bars[0].height_pct == round(1 / 7 * 100, 1)
    assert bars[1].height_pct == round(2 / 7 * 100, 1)
    assert bars[0].no_target is False
    # No target -> lowest level + no_target=True
    assert bars[2].height_pct == round(1 / 7 * 100, 1)
    assert bars[2].no_target is True
    # HR 70-80% (mid 75 -> HR Z3 = 3/5 = 60.0%)
    assert bars[3].height_pct == 60.0

    view = wchart.chart_view(w, {"ftp": 250, "max_hr": 185})
    assert view["bars"][2]["no_target"] is True
    assert view["bars"][0]["title"] == "Warm-up"
    assert view["bars"][1]["title"] == "Work"
    assert view["bars"][2]["title"] == "Recovery"
    assert view["bars"][0]["target"].startswith("Power 45-55% FTP")
    assert view["bars"][2]["target"] == "No target"
    # Stored/Connect constants unchanged
    assert calendar.STEP_TYPES["active"] == "Bike"
    assert calendar.TARGET_KINDS["open"] == "No Target"
    assert calendar.TARGET_KINDS["power_pct_ftp"] == "Custom Power"


def test_plan_card_step_list_plain_names_and_workout_page_plain_names(signed_in):
    thread_id, _ = seed_plan_card.seed(1)
    chat = signed_in.get(f"/coach?thread={thread_id}")
    assert chat.status_code == 200
    assert "Because of" not in chat.text
    assert "4 x" in chat.text
    assert "Warm-up · 10:00 · Power 55-65% FTP" in chat.text
    assert "Recovery · 3:00 · Power 50-60% FTP" in chat.text
    assert "Cool-down · 10:00 · Power 45-55% FTP" in chat.text
    assert "Custom Power" not in chat.text

    # Workout page also shows plain names and hatched class for no-target step
    w = calendar.Workout(
        name="Plain Names Ride",
        items=[
            calendar.Step(
                type="warmup",
                duration_kind="time",
                duration_s=300,
                target=calendar.Target(kind="power_pct_ftp", low_pct=50, high_pct=60),
            ),
            calendar.Step(type="active", duration_kind="time", duration_s=300),
            calendar.Step(type="recover", duration_kind="time", duration_s=300),
            calendar.Step(type="cooldown", duration_kind="time", duration_s=300),
        ],
    )
    wid = calendar.save_workout(1, None, w, date(2026, 12, 17), source="athlete")
    page = signed_in.get(f"/workouts/{wid}")
    assert page.status_code == 200
    assert "Warm-up" in page.text and "Work" in page.text and "Recovery" in page.text and "Cool-down" in page.text
    assert "Power 50-60% FTP" in page.text
    assert "No target" in page.text
    assert "Custom Power" not in page.text
    assert "sbar-open" in page.text


def test_planned_seconds_excludes_missed_sessions(signed_in):
    today = date(2026, 12, 17)
    w = calendar.Workout(
        name="Spin",
        items=[calendar.Step(type="active", duration_kind="time", duration_s=1800)],
    )
    wid = calendar.save_workout(1, None, w, today, source="athlete")
    # Yesterday (missed) + tomorrow (upcoming)
    calendar.schedule(1, wid, date(2026, 12, 16), today, source="athlete")
    calendar.schedule(1, wid, date(2026, 12, 18), today, source="athlete")
    sessions = calendar.sessions(1, date(2026, 12, 14), date(2026, 12, 20), today)
    assert any(s.missed for s in sessions)
    assert cp.planned_seconds(sessions, None) == 1800
    assert cp.planned_seconds(sessions, "cycling") == 1800
    assert cp.planned_seconds(sessions, "running") == 0


def test_saw_page_shows_refused_calls_and_total(signed_in, monkeypatch):
    from cyclotron.coach import api as coach

    monkeypatch.setattr(
        coach,
        "what_the_coach_saw",
        lambda athlete_id, pkg_id: {
            "built_utc": "2026-12-17T09:00:00Z",
            "sections": {},
            "text": "raw",
            "calls": [
                {
                    "started_utc": "2026-12-17T09:00:00Z",
                    "kind": "plan",
                    "model": "claude-opus-5-5",
                    "input_tokens": 5000,
                    "cache_read_tokens": 10000,
                    "cache_write_tokens": 2000,
                    "output_tokens": 1000,
                    "refused": 1,
                },
                {
                    "started_utc": "2026-12-17T09:00:05Z",
                    "kind": "plan",
                    "model": "claude-opus-5-5",
                    "input_tokens": 5000,
                    "cache_read_tokens": 10000,
                    "cache_write_tokens": 0,
                    "output_tokens": 1000,
                    "refused": 0,
                },
            ],
            "totals": {
                "input_tokens": 10000,
                "cache_read_tokens": 20000,
                "cache_write_tokens": 2000,
                "output_tokens": 2000,
                "cost_text": "about $0.09",
            },
        },
    )
    resp = signed_in.get("/saw/1")
    assert resp.status_code == 200
    assert "Refused" in resp.text
    assert "Total (about $0.09)" in resp.text
    assert "10,000" in resp.text and "2,000" in resp.text
