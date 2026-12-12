"""Tests for Home 4+8 layout, Breathing rate history, chart trend/multi-series overlays, and 4a Dated points."""

from datetime import date, timedelta

from cyclotron.athletes import api as athletes
from cyclotron.health import api as health
from cyclotron.trends import api as trends
from cyclotron.web import _chart


def test_chart_overlays_and_multi_value_cursor():
    d1, d2 = date(2026, 11, 1), date(2026, 11, 2)
    chart = _chart.build(
        [(d1, 10.0), (d2, 12.0)],
        d1,
        d2,
        False,
        "",
        1,
        extra=[
            ("Fatigue", "var(--z4)", False, [(d1, 14.0), (d2, 18.0)]),
            ("Form", "var(--z3)", False, [(d1, -4.0), (d2, -6.0)]),
        ],
        main_label="Fitness",
    )
    assert len(chart["lines"]) == 2
    assert [k["label"] for k in chart["key"]] == ["Fitness", "Fatigue", "Form"]
    assert float(chart["ys"][0]) >= 18.0 and float(chart["ys"][-1]) <= -6.0
    assert chart["cursor"][1]["value"] == "Fitness 12"
    assert chart["cursor"][1]["extra"] == ["Fatigue 18", "Form -6"]


def test_history_trend_lines_fff_multi_series_and_dated_points_only_on_steps(signed_in, monkeypatch):
    d1, d2 = date.today() - timedelta(days=2), date.today() - timedelta(days=1)
    monkeypatch.setattr(
        trends,
        "series",
        lambda a, start=None, end=None: [
            {
                "date": d1.isoformat(),
                "fitness": 10.0,
                "fatigue": 14.0,
                "form": -4.0,
                "load_7d": 30.0,
                "usual_load": 20.0,
                "resting_hr_7d": 60.0,
                "hrv_7d": 35.0,
                "sleep_7d": 28800.0,
                "breathing_7d": 17.5,
            },
            {
                "date": d2.isoformat(),
                "fitness": 11.0,
                "fatigue": 16.0,
                "form": -5.0,
                "load_7d": 34.0,
                "usual_load": 21.0,
                "resting_hr_7d": 61.0,
                "hrv_7d": 34.0,
                "sleep_7d": 27000.0,
                "breathing_7d": 18.0,
            },
        ],
    )
    monkeypatch.setattr(
        health,
        "days",
        lambda a, start, end: [
            {
                "date": d1.isoformat(),
                "resting_hr": 59,
                "hrv_overnight_ms": 36,
                "sleep_s": 28800,
                "breathing_brpm": 17.0,
            },
            {
                "date": d2.isoformat(),
                "resting_hr": 62,
                "hrv_overnight_ms": 32,
                "sleep_s": 25200,
                "breathing_brpm": 19.0,
            },
        ],
    )
    athletes.add_value(1, "weight", 68.5, "weigh_in", d1)
    athletes.add_value(1, "weight", 68.2, "weigh_in", d2)

    # Step figure (FTP) keeps Dated points
    assert "Dated points" in signed_in.get("/history/ftp?range=6w").text

    # Fitness, fatigue, form shows all 3 lines + key and omits Dated points
    fff = signed_in.get("/history/fitness?range=6w").text
    assert "Fitness, fatigue, form" in fff and "Fatigue" in fff and "Form" in fff and "Dated points" not in fff

    # 7-day load shows Usual load dashed line and omits Dated points
    load = signed_in.get("/history/load_7d?range=6w").text
    assert "Usual load" in load and "ln-dash" in load and "Dated points" not in load

    # Morning readings (including new /history/breathing) and Weight show 7-day average trend line and omit Dated points
    for key in ("resting_hr", "hrv", "sleep", "breathing", "weight"):
        page = signed_in.get(f"/history/{key}?range=6w").text
        assert "7-day average" in page and "ln-dash" in page and "Dated points" not in page
