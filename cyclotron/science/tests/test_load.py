"""Ports the maths of v1 tests/test_load.py (annex E.7), plus D2 section 4's 7-day resting HR and fitness model.
The processing and late-fill tests are ported to analysis."""

from datetime import date, timedelta

import pytest

from cyclotron.science import _load as load


def test_trimp_against_hand_worked_figures():
    # 60 minutes at 120 bpm, resting 50, max 186: HRr = 70 / 136 = 0.5147.
    # Men: 60 x 0.5147 x 0.64 x e^(1.92 x 0.5147) = 60 x 0.5147 x 1.7194 = 53.1
    # Women: 60 x 0.5147 x 0.86 x e^(1.67 x 0.5147) = 62.7
    hr = [120] * 3600
    assert load.trimp(hr, 186, 50, "male") == 53.1
    assert load.trimp(hr, 186, 50, "female") == 62.7
    # Second by second: 30 minutes at 160 and 30 at 120 is 99.9 (the session-average form would give less).
    assert load.trimp([160] * 1800 + [120] * 1800, 186, 50, "male") == 99.9


def test_trimp_keeps_hrr_between_0_and_1_and_skips_seconds_without_heart_rate():
    assert load.trimp([40] * 600, 186, 50, "male") == 0.0
    assert load.trimp([200] * 60, 186, 50, "male") == load.trimp([186] * 60, 186, 50, "male")
    assert load.trimp([120, None, 0] * 1200, 186, 50, "male") == load.trimp([120] * 1200, 186, 50, "male")


@pytest.mark.parametrize(("max_hr", "resting", "sex"), [(None, 50, "male"), (186, None, "male"), (186, 50, None)])
def test_a_missing_input_leaves_trimp_blank(max_hr, resting, sex):
    assert load.trimp([120] * 60, max_hr, resting, sex) is None


def test_no_heart_rate_and_resting_above_max():
    assert load.trimp([None] * 60, 186, 50, "male") is None
    with pytest.raises(ValueError):
        load.trimp([120], 60, 70, "male")


def test_resting_hr_is_the_7_day_mean_with_3_readings():
    day = date(2026, 12, 10)
    readings = {day: 50, day - timedelta(days=2): 52, day - timedelta(days=6): 48, day - timedelta(days=7): 90}
    assert load.resting_hr_7d(readings, day) == 50.0  # the 8th day back is outside the window
    assert load.resting_hr_7d({day: 50, day - timedelta(days=1): 52}, day) is None  # waits with fewer than 3


def test_fitness_fatigue_form():
    days = [(date(2026, 12, 1) + timedelta(days=i), 100.0) for i in range(3)]
    out = load.fitness_fatigue_form(days)
    # day 1: fitness 100/42 = 2.4, fatigue 100/7 = 14.3, form 0 (from yesterday's zeros)
    assert out[0] == {"day": date(2026, 12, 1), "fitness": 2.4, "fatigue": 14.3, "form": 0.0}
    assert out[1]["form"] == round(100 / 42 - 100 / 7, 1)


def test_session_rpe_is_rpe_times_minutes():
    assert load.session_rpe(6, 45) == 270.0 and load.session_rpe(None, 45) is None
