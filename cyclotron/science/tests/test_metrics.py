"""Ports v1 tests/test_metrics.py (figure maths; made-up data). Its page parts (zone bars, titles) are ported to web."""

from cyclotron.science import _metrics as metrics


def test_best_efforts_on_steady_and_burst():
    power = [100] * 600
    power[100:105] = [500] * 5
    best = metrics.best_efforts_at(power)
    assert best[5] == (500, 100)
    assert best[300][0] == round((100 * 295 + 500 * 5) / 300)
    assert 1200 not in best


def test_no_data_seconds_are_left_out_not_counted_as_zero():
    power = [200] * 600
    power[300] = None  # one second without a power value (the second the timer restarts)
    assert metrics.best_efforts_at(power)[600][0] == 200
    assert round(metrics.normalized_power(power)) == 200
    # A window needs a value in at least half its seconds.
    patchy = [200] * 100 + [None] * 500
    found = metrics.best_efforts_at(patchy)
    assert found[60][0] == 200 and found[120][0] == 200 and 300 not in found


def test_normalized_power_of_steady_effort_equals_average():
    assert round(metrics.normalized_power([150] * 600)) == 150


def test_hr_drift_positive_when_heart_rate_rises():
    power = [150] * 2400
    hr = [130] * 1200 + [143] * 1200
    assert metrics.hr_drift(power, hr) == round((150 / 130 - 150 / 143) / (150 / 130) * 100, 1)
    assert metrics.hr_drift([150] * 600, [130] * 600) is None


def test_durability_after_work_per_kg():
    power = [200] * 9000  # 1800 kJ in 2.5 hours: 25.7 kJ/kg at 70 kg
    result = metrics.durability(power, 70.0)
    assert set(result) == {10, 15, 20}
    assert result[10] == {300: 200, 1200: 200}
    assert result[15] == {300: 200, 1200: 200}
    assert metrics.durability(power, None) == {}  # no weight on record: no per-kg figures


def test_durability_15_kj_per_kg_step():
    # 70 kg rider: 15 kJ/kg = 1050 kJ (5250 s at 200 W); total 6600 s = 1320 kJ (18.9 kJ/kg, crosses 15 not 20)
    power = [200] * 5250 + [230] * 1350
    result = metrics.durability(power, 70.0)
    assert set(result) == {10, 15}
    assert result[15] == {300: 230, 1200: 230}


def test_tss_and_if_from_np_timer_time_and_the_days_ftp():
    assert metrics.intensity(150, 3600, 150) == (100.0, 1.0)
    assert metrics.intensity(120, 5400, 150) == (96.0, 0.8)
    assert metrics.intensity(120, 5400, None) is None


def test_last_hour_against_minutes_15_to_75_at_the_rides_own_heart_rate():
    minutes = [(m, (130, 150)) for m in range(240)]
    minutes[200:] = [(m, (130, 135)) for m in range(200, 240)]  # last 40 minutes slower at the same HR
    found = metrics.last_hour(minutes, 240 * 60)
    assert found == {"reference_hr_bpm": 130, "early_w": 150, "late_w": 135, "change_pct": -10.0}
    assert metrics.last_hour(minutes[:170], 170 * 60) is None  # under 3 hours


def test_hr_minutes_count_every_minute():
    power = [150] * 900
    power[600:660] = [0, 350] * 30  # spiky minute with coasting still counts
    power[0:60] = [100] * 60  # warm-up counts
    hr = [135] * 900
    hr[300:360] = [None] * 60  # no heart rate: not counted
    minutes = metrics.hr_minutes(power, hr)
    assert len(minutes) == 14
    assert minutes[0] == (0, (135, 100)) and (10, (135, 175)) in minutes
    assert 5 not in [m for m, _ in minutes]  # the minute keeps its place on timer time
    assert metrics.max_hr_5s([120] * 10 + [181] * 5 + [120] * 10) == 181


def test_best_efforts_21():
    assert len(metrics.BEST_EFFORT_SECONDS) == 21
    assert {180, 420, 720} <= set(metrics.BEST_EFFORT_SECONDS)


def test_np_pauses_use_only_windows_ending_while_moving():
    power = [200] * 60 + [0] * 30 + [200] * 60
    moving = [True] * 60 + [False] * 30 + [True] * 60
    with_pause = metrics.normalized_power(power, moving)
    assert with_pause is not None and with_pause > metrics.normalized_power(power) * 0.99
    assert round(metrics.normalized_power([200] * 60)) == 200


def test_durability_carries_work_done_above_cp():
    power = [300] * 3600 + [200] * 1800
    found = metrics.durability(power, 70.0, cp=250)
    # 10 kJ/kg at 70 kg is 700 kJ: reached after 2,334 s at 300 W, with 2334 x 50 J = 116.7 kJ above CP = 1.67 kJ/kg
    assert found[10]["above_cp_kj_per_kg"] == 1.67
