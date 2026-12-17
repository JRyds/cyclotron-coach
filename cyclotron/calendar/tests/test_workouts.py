"""Tests for calendar workout, step, repeat, target validation, non-ERG rule, and figures."""

from datetime import date

import pytest
from pydantic import ValidationError

from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar


def _step(**overrides) -> dict:
    base = {"item": "step", "type": "active", "duration_kind": "time", "duration_s": 300}
    return {**base, **overrides}


def _workout(**overrides) -> dict:
    base = {"name": "Tempo", "items": [_step()]}
    return {**base, **overrides}


def test_target_validation_ranges_and_families():
    assert calendar.Target().kind == "open"
    assert calendar.Target(kind="power_zone", zone=7).zone == 7
    assert calendar.Target(kind="hr_zone", zone=5).zone == 5
    assert calendar.Target(kind="power_pct_ftp", low_pct=30, high_pct=300).high_pct == 300
    assert calendar.Target(kind="hr_pct_max", low_pct=50, high_pct=100).low_pct == 50
    assert calendar.Target(kind="cadence", low_rpm=1, high_rpm=255).high_rpm == 255
    assert calendar.Target(kind="speed", low_kmh=25.5, high_kmh=30.0).low_kmh == 25.5

    for bad in (
        {"kind": "power_zone", "zone": 8},
        {"kind": "hr_zone", "zone": 6},
        {"kind": "power_pct_ftp", "low_pct": 29, "high_pct": 100},
        {"kind": "power_pct_ftp", "low_pct": 95, "high_pct": 90},
        {"kind": "hr_pct_max", "low_pct": 49, "high_pct": 80},
        {"kind": "hr_pct_max", "low_pct": 80, "high_pct": 101},
        {"kind": "cadence", "low_rpm": 0, "high_rpm": 90},
        {"kind": "speed", "low_kmh": 0, "high_kmh": 30},
        {"kind": "open", "zone": 2},
    ):
        with pytest.raises(ValidationError):
            calendar.Target.model_validate(bad)


def test_step_rules_rest_secondary_and_durations():
    with pytest.raises(ValidationError, match="rest step has no target"):
        calendar.Step(
            type="rest", duration_kind="time", duration_s=60, target=calendar.Target(kind="power_zone", zone=1)
        )
    with pytest.raises(ValidationError, match="secondary target needs a primary"):
        calendar.Step(
            type="active",
            duration_kind="time",
            duration_s=300,
            secondary=calendar.Target(kind="cadence", low_rpm=85, high_rpm=95),
        )
    with pytest.raises(ValidationError, match="different kind"):
        calendar.Step(
            type="active",
            duration_kind="time",
            duration_s=300,
            target=calendar.Target(kind="power_zone", zone=4),
            secondary=calendar.Target(kind="power_pct_ftp", low_pct=90, high_pct=95),
        )
    ok = calendar.Step(
        type="active",
        duration_kind="time",
        duration_s=300,
        target=calendar.Target(kind="power_zone", zone=4),
        secondary=calendar.Target(kind="cadence", low_rpm=85, high_rpm=95),
    )
    assert len(ok.targets) == 2

    # All duration kinds
    assert calendar.Step(type="warmup", duration_kind="lap_press").duration_s is None
    assert calendar.Step(type="active", duration_kind="distance", duration_m=5000).duration_m == 5000
    assert calendar.Step(type="active", duration_kind="calories", duration_kcal=200).duration_kcal == 200
    assert calendar.Step(type="recover", duration_kind="hr_below", duration_pct=65).duration_pct == 65
    assert calendar.Step(type="active", duration_kind="power_above", duration_pct=110).duration_pct == 110


def test_repeat_and_intent_validation():
    with pytest.raises(ValidationError, match="Skip Last Recover"):
        calendar.Repeat(
            count=3, skip_last_recover=True, steps=[calendar.Step(type="active", duration_kind="time", duration_s=300)]
        )
    rep = calendar.Repeat(
        count=3,
        skip_last_recover=True,
        steps=[
            calendar.Step(type="active", duration_kind="time", duration_s=300),
            calendar.Step(type="recover", duration_kind="time", duration_s=120),
        ],
    )
    w = calendar.Workout(name="3x5", intent="unstructured", items=[rep])
    assert w.intent == "unstructured"
    assert calendar.Workout(name="Test", intent="test_20min", items=[rep]).intent == "test_20min"
    with pytest.raises(ValidationError, match="intent"):
        calendar.Workout(name="Bad", intent="not_a_real_intent", items=[rep])


def test_non_erg_three_minute_rule():
    expected = (
        "Without ERG every step must last at least 3 minutes. "
        "Use longer efforts and recoveries, not steps without a target."
    )
    short_target = _workout(
        items=[_step(duration_s=120, target={"kind": "power_pct_ftp", "low_pct": 100, "high_pct": 110})]
    )
    probs = calendar.check_workout(short_target, erg_on=False)
    assert len(probs) == 1
    assert probs[0].message == expected
    assert calendar.check_workout(short_target, erg_on=True) == []

    # 2-minute no-target recover refused without ERG, accepted with ERG
    short_recover = _workout(items=[_step(type="recover", duration_s=120)])
    probs_rec = calendar.check_workout(short_recover, erg_on=False)
    assert len(probs_rec) == 1
    assert probs_rec[0].message == expected
    assert calendar.check_workout(short_recover, erg_on=True) == []

    # Inside a repeat: short no-target step refused without ERG, accepted with ERG
    short_repeat = _workout(
        items=[
            {
                "item": "repeat",
                "count": 3,
                "steps": [_step(duration_s=180), _step(type="recover", duration_s=120)],
            }
        ]
    )
    probs_rep = calendar.check_workout(short_repeat, erg_on=False)
    assert len(probs_rep) == 1
    assert probs_rep[0].item == 0 and probs_rep[0].step == 1
    assert probs_rep[0].message == expected
    assert calendar.check_workout(short_repeat, erg_on=True) == []

    # 180s exactly and untimed steps are allowed without ERG
    assert (
        calendar.check_workout(
            _workout(items=[_step(duration_s=180, target={"kind": "power_zone", "zone": 4})]), erg_on=False
        )
        == []
    )
    assert (
        calendar.check_workout(
            _workout(items=[{"item": "step", "type": "warmup", "duration_kind": "lap_press"}]), erg_on=False
        )
        == []
    )
    assert (
        calendar.check_workout(
            _workout(
                items=[
                    {"item": "step", "type": "recover", "duration_kind": "hr_below", "duration_pct": 65},
                    {"item": "step", "type": "active", "duration_kind": "power_above", "duration_pct": 110},
                ]
            ),
            erg_on=False,
        )
        == []
    )


def test_non_erg_refuses_distance_and_calorie_steps():
    expected = (
        "Without ERG every step must last at least 3 minutes. "
        "Use time steps of 3 minutes or more, not distance or calories."
    )
    dist_open = _workout(items=[{"item": "step", "type": "active", "duration_kind": "distance", "duration_m": 5000}])
    dist_target = _workout(
        items=[
            {
                "item": "step",
                "type": "active",
                "duration_kind": "distance",
                "duration_m": 5000,
                "target": {"kind": "power_pct_ftp", "low_pct": 70, "high_pct": 80},
            }
        ]
    )
    cal_open = _workout(items=[{"item": "step", "type": "active", "duration_kind": "calories", "duration_kcal": 200}])
    in_repeat = _workout(
        items=[
            {
                "item": "repeat",
                "count": 2,
                "steps": [
                    {"item": "step", "type": "active", "duration_kind": "distance", "duration_m": 2000},
                    {"item": "step", "type": "recover", "duration_kind": "calories", "duration_kcal": 50},
                ],
            }
        ]
    )

    for w in (dist_open, dist_target, cal_open):
        probs = calendar.check_workout(w, erg_on=False)
        assert len(probs) == 1 and probs[0].message == expected
        assert calendar.check_workout(w, erg_on=True) == []

    probs_rep = calendar.check_workout(in_repeat, erg_on=False)
    assert len(probs_rep) == 2
    assert [(p.item, p.step) for p in probs_rep] == [(0, 0), (0, 1)]
    assert all(p.message == expected for p in probs_rep)
    assert calendar.check_workout(in_repeat, erg_on=True) == []


def test_planned_seconds_figures_and_chart():
    today = date(2026, 12, 16)
    athletes.save_profile(1, time_zone="Europe/Madrid")
    athletes.add_value(1, "ftp", 250, "settings", today)
    athletes.add_value(1, "max_hr", 195, "settings", today)

    w = calendar.Workout(
        name="Mixed",
        items=[
            calendar.Step(type="warmup", duration_kind="lap_press"),
            calendar.Repeat(
                count=2,
                skip_last_recover=True,
                steps=[
                    calendar.Step(
                        type="active",
                        duration_kind="time",
                        duration_s=300,
                        target=calendar.Target(kind="power_pct_ftp", low_pct=90, high_pct=95),
                    ),
                    calendar.Step(
                        type="recover",
                        duration_kind="hr_below",
                        duration_pct=70,
                        target=calendar.Target(kind="hr_pct_max", low_pct=60, high_pct=70),
                    ),
                ],
            ),
        ],
    )
    # 2x300s timed + 1 lap_press + 1 hr_below (second recover skipped)
    assert calendar.planned_seconds(w) == 600
    assert calendar.total_time(w) == (600, 2)
    assert calendar.duration_text(w) == "10:00 + 2 untimed steps"

    figs = calendar.workout_figures(1, w, today)
    assert figs["ftp"] == 250
    assert figs["max_hr"] == 195
    # 195 * 70% = 136.5 -> half-up = 137 bpm
    assert figs["steps"][1]["steps"][1]["duration_abs"] == 137
    # 250 * 95% = 237.5 -> half-up = 238 W
    assert figs["steps"][1]["steps"][0]["target_abs"] == (225, 238)

    bars = calendar.chart(w)
    assert len(bars) == 4  # warmup, active, recover, active (last recover skipped)
    assert round(sum(b.width_pct for b in bars), 1) == 100.0
