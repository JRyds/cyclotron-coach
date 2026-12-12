"""Tests for the 2.0.5 display fixes and JP-approved proposals (docs/gemini/display-issues.md)."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.dataprofile import api as dataprofile
from cyclotron.health import api as health
from cyclotron.platform import api as platform
from cyclotron.trends import api as trends
from cyclotron.web import _chart
from cyclotron.web.tests.conftest import token
from tests import fit_samples


def _add_activity(kind: str = "ride", garmin_id: str = "10") -> int:
    path = platform.data_path() / f"fit/1/{garmin_id}.fit"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(fit_samples.ride() if kind == "ride" else fit_samples.strength())
    aid = activities.add_from_fit(1, garmin_id, f"fit/1/{garmin_id}.fit", {})
    analysis.process(1, aid)
    return aid


def test_history_direct_page_and_popout_links_and_home_active(signed_in):
    full = signed_in.get("/history/ftp?range=6w").text
    assert 'data-pop href="/history/' not in full
    assert "Over time" in full and "table-scroll wide" in full
    assert 'href="/" class="here" aria-current="page"' in full
    part = signed_in.get("/history/ftp?range=6w&part=1").text
    assert 'data-pop href="/history/' in part and "Over time" in part


def test_ef_chart_scale_and_precision_and_vo2max_history(signed_in, monkeypatch):
    chart = _chart.build(
        [(date(2026, 11, 1), 0.58), (date(2026, 12, 1), 0.64)], date(2026, 11, 1), date(2026, 12, 1), False, "", 2
    )
    assert float(chart["ys"][0]) <= 1.0 and float(chart["ys"][-1]) >= 0.4
    assert chart["cursor"][0]["value"] == "0.58"
    monkeypatch.setattr(trends, "vo2max_series", lambda a, until: [{"date": "2026-12-01", "value": 44.2}])
    home = signed_in.get("/").text
    assert 'href="/history/vo2max"' in home
    page = signed_in.get("/history/vo2max?range=all").text
    assert "Cycling VO2 max" in page and "44.2" in page


def test_home_last_night_integers_latest_fallback_and_phone_grid(signed_in, monkeypatch):
    yesterday = date.today() - timedelta(days=1)
    monkeypatch.setattr(
        health,
        "days",
        lambda a, start, end: [
            {
                "date": yesterday.isoformat(),
                "resting_hr": 58,
                "hrv_overnight_ms": 42,
                "sleep_s": 28800,
                "breathing_brpm": 18.0,
            }
        ],
    )
    monkeypatch.setattr(
        dataprofile,
        "get",
        lambda a, d: {
            "recovery": {"rhr": {"usual_low": 55.0, "usual_high": 60.0}, "hrv": {"usual_low": 38.4, "usual_high": 46.2}}
        },
    )
    home = signed_in.get("/").text
    assert 'id="sec-morning" class="card-grid"' in home
    assert f"· {yesterday.day} {yesterday:%b}" in home
    assert '58 <span class="text-unit">bpm</span>' in home and "58.0" not in home
    assert '42 <span class="text-unit">ms</span>' in home and "42.0" not in home
    assert '18 <span class="text-unit">brpm</span>' in home and 'href="/history/breathing"' in home
    assert "Usual 55-60" in home and "Usual 38-46" in home
    assert "Latest," not in home


def test_home_card_polish_intensity_mix_and_readable_break_dates(signed_in, monkeypatch):
    monkeypatch.setattr(
        trends,
        "day",
        lambda a, d: {
            "fitness": 12.0,
            "fatigue": 15.0,
            "form": -3.0,
            "settling": 0,
            "load_7d": 33.0,
            "usual_load": 14.0,
            "fitness_line": 3.4,
            "fitness_colour": "green",
            "watts_at_set_hr": 150,
            "set_hr": 130,
            "estimated_ftp": {"value": 240, "from": "2026-12-01"},
            "intensity": {"28": {"low": 3000, "high": 600, "above": 100}},
        },
    )
    monkeypatch.setattr(
        dataprofile,
        "get",
        lambda a, d: {
            "aerobic": {"ef_6w": 1.12, "ef_6w_n": 1},
            "capacity": {"cp_from_rides": {"cp": 230, "w_prime_kj": 15.4}},
        },
    )
    home = signed_in.get("/").text
    assert "fit-green" in home and "Aerobic fitness" in home and "EF 1.12" in home
    assert "eFTP 240 W" in home and "Estimated from rides" not in home
    assert "W′ 15.4 kJ</span>" in home and ", from rides" not in home
    assert 'href="/history/load_7d"' in home and "Usual 14" in home
    assert 'href="/history/max_hr"' not in home
    assert 'class="gcard mix-card"' in home and home.count("Intensity mix") == 1
    assert "–" in home
    assert 'href="/history/load_7d?range=3m">7-day load</a>' in signed_in.get("/history/fitness").text

    # Before a 5-ride baseline exists, Aerobic fitness shows EF and singular/plural ride count
    monkeypatch.setattr(trends, "day", lambda a, d: {"fitness": None, "load_7d": None, "fitness_line": None})
    home_ef = signed_in.get("/").text
    assert 'href="/history/ef"' in home_ef and "Median of 1 endurance ride, 6 weeks" in home_ef

    b_start, b_end = (date.today() - timedelta(days=5)).isoformat(), (date.today() - timedelta(days=1)).isoformat()
    monkeypatch.setattr(
        athletes, "profile", lambda a: {"onboarded_utc": "2020-01-01T00:00:00Z", "time_zone": "Europe/Berlin"}
    )
    monkeypatch.setattr(
        trends,
        "breaks",
        lambda a: [{"id": 9, "start_date": b_start, "end_date": b_end, "found_by": "cyclotron", "answered_utc": None}],
    )
    items = [n for n in coach.needs_you(1) if n["kind"] == "break"]
    assert items and b_start not in items[0]["text"] and b_end not in items[0]["text"]


def test_activities_filter_preservation_and_inline_unhide(signed_in):
    aid = _add_activity("ride", "21")
    activities.hide(1, aid, True)
    page = signed_in.get("/activities?sport=cycling&hidden=1")
    assert 'href="/activities?sport=running&amp;hidden=1"' in page.text
    assert 'href="/activities?sport=cycling">Hide hidden activities</a>' in page.text
    assert ">Unhide</button>" in page.text and 'name="back" value="/activities?sport=cycling&amp;hidden=1"' in page.text
    resp = signed_in.post(
        f"/activities/{aid}/hide",
        data={"csrf_token": token(page), "hidden": "0", "back": "/activities?sport=cycling&hidden=1"},
        follow_redirects=False,
    )
    assert resp.headers["location"] == "/activities?sport=cycling&hidden=1"
    assert not activities.get(1, aid)["hidden"]


def test_activity_page_sport_words_buttons_and_chip_opener(signed_in):
    sid = _add_activity("strength", "22")
    page = signed_in.get(f"/activities/{sid}").text
    assert "Strength · " in page and "No notes yet for this session." in page
    assert 'class="secondary">Save without coaching</button>' in page
    assert 'class="secondary">Hide this activity</button>' in page and 'class="act-hide"' in page
    assert "data-opens-log" in page or "log-edit" in page


def test_coach_chat_bubble_cards_and_saw_back_link(signed_in, monkeypatch):
    msg = {
        "id": 1,
        "kind": "chat",
        "role": "coach",
        "text": "Take it easy.",
        "paired": False,
        "open": False,
        "answer": None,
        "body": None,
        "package_id": 5,
        "actions": [
            {
                "id": 2,
                "kind": "break",
                "status": "open",
                "proposal": {"summary": "Easy day", "reason": "Low HRV", "content": {}},
            }
        ],
    }
    monkeypatch.setattr(
        coach,
        "thread",
        lambda a, thread_id=None, activity_id=None: {
            "id": 4,
            "messages": [msg],
            "questions": [],
            "has_note": False,
            "note_stale": False,
            "note_due": False,
        },
    )
    monkeypatch.setattr(coach, "seen", lambda a, tid: None)
    page = signed_in.get("/coach?thread=4").text
    assert 'class="bubble-text"' in page and 'class="bubble-cards"' in page
    assert 'href="/saw/5?back=/coach%3Fthread%3D4"' in page
    monkeypatch.setattr(
        coach,
        "what_the_coach_saw",
        lambda a, pid: {
            "built_utc": "2026-12-10T22:40:00Z",
            "calls": [
                {
                    "started_utc": "2026-12-10T22:40:00Z",
                    "kind": "check",
                    "model": "claude-opus-5-5",
                    "input_tokens": 1200,
                    "cache_read_tokens": 0,
                    "cache_write_tokens": 28390,
                    "output_tokens": 592,
                }
            ],
            "sections": {},
            "text": "raw",
        },
    )
    saw = signed_in.get("/saw/5?back=/coach?thread=4").text
    assert 'class="back-link" href="/coach?thread=4"' in saw and "28,390" in saw and "table-scroll wide" in saw


def test_settings_numbers_log_rider_coach_garmin_and_anthropic(signed_in, monkeypatch):
    numbers = signed_in.get("/settings/numbers").text
    assert (
        "Set your max HR first" not in numbers
        and "bpm</b>, the middle of your Z2" in numbers
        and "zone-intro" in numbers
    )

    platform.log(1, "coach", "warning", "older athlete event", "coach")
    platform.log(None, "database", "ok", "newer shared event", "platform")
    log_page = signed_in.get("/settings/log").text
    assert log_page.index("newer shared event") < log_page.index("older athlete event")

    monkeypatch.setattr(
        dataprofile,
        "get",
        lambda a, d: {
            "history_starts": "2026-10-01",
            "coverage": [{"seconds": 5, "record": 400, "real_effort": True, "best_real": {"watts": 400}}],
            "records": {"all": {"5": {"watts": 400, "date": "2026-10-07"}}, "90d": {}, "6w": {}},
            "typical": [],
            "aerobic": {"endurance_rides_6w": 1},
            "capacity": {"vo2max_note": "none"},
            "load": {"weeks": []},
            "recovery": {"rhr": {"usual_low": 57.0, "usual_high": 61.0, "latest": 60.0, "days": 10}},
            "technique": {"rides": 0},
        },
    )
    rider = signed_in.get("/settings/rider").text
    assert (
        "table-scroll wide" in rider
        and '<span class="ok">yes</span>' in rider
        and '<table class="kv">' in rider
        and "57-61" in rider
    )

    assert ">Suggestions</option>" in signed_in.get("/settings/coach").text
    assert '<p class="ok">Garmin key saved' in signed_in.get("/settings/garmin").text
    assert '<p class="missing">' in signed_in.get("/settings/anthropic").text
