"""Ports v1 tests/test_trends.py and tests/test_progress.py (annex C.11, E) to v2's trends module."""

from datetime import date, timedelta

from cyclotron.trends import _aerobic, _breaks, _days, _markers
from cyclotron.trends._history import EnduranceRide, History

D = date(2026, 11, 1)


def day(n: int) -> date:
    return D + timedelta(days=n)


def history(loads: dict[int, float], **kw) -> History:
    h = History(**kw)
    h.load_by_day = {day(n): v for n, v in loads.items()}
    h.activity_days = sorted(h.load_by_day)
    h.first_day = h.activity_days[0] if h.activity_days else None
    return h


def test_seven_day_load_and_the_usual_week_from_the_six_weeks_before():
    h = history({n: 10.0 for n in range(60)})
    assert _days.loads(h, day(47)) == (70.0, None)
    assert _days.loads(h, day(48)) == (70.0, 70.0)
    h.load_by_day[day(48)] = 80.0
    assert _days.loads(h, day(48)) == (140.0, 70.0)
    assert _days.loads(h, day(55)) == (70.0, round((41 * 10 + 80) / 6, 1))


def test_band_seconds_over_four_and_six_weeks():
    h = history({0: 1})
    h.bands = [(day(0), 600.0, 60.0, 6.0), (day(20), 100.0, 0.0, 0.0)]
    assert _days.band_seconds(h, day(30), 28) == {"low": 100.0, "high": 0.0, "above": 0.0}
    assert _days.band_seconds(h, day(30), 42) == {"low": 700.0, "high": 60.0, "above": 6.0}


def endurance_history(efs: list[tuple[int, float]]) -> History:
    h = history({n: 50.0 for n, _ in efs})
    h.endurance = [EnduranceRide(day(n), ef, []) for n, ef in efs]
    return h


def test_no_line_until_the_six_week_baseline_holds_five_endurance_rides():
    h = endurance_history([(0, 1.0), (7, 1.0), (14, 1.0), (21, 1.0), (35, 1.0), (50, 1.1)])
    assert _aerobic.baseline(h, day(0), day(40), None, day(0)) is None
    base = _aerobic.baseline(h, day(0), day(41), None, day(0))
    assert base is not None and base.ef == 1.0
    assert _aerobic.baseline(endurance_history([(0, 1.0), (10, 1.0)]), day(0), day(60), None, day(0)) is None
    assert _aerobic.fitness_pct(base, 1.05, None) == 5.0


def test_the_baseline_starts_again_after_a_training_break_but_not_after_an_easy_week():
    h = endurance_history([(0, 1.0), (30, 1.0), (60, 1.2)])
    easy = [{"kind": "easy_week", "end_date": day(40).isoformat()}]
    rest = [{"kind": "training_break", "end_date": day(40).isoformat()}]
    assert _aerobic.baseline_start(h, easy, day(70)) == day(0)
    assert _aerobic.baseline_start(h, rest, day(70)) == day(60)


def test_colour_needs_a_move_over_3_percent_and_the_last_two_rides_on_that_side():
    base = _aerobic.Baseline(ef=1.0, whr=None, whr_set_hr=None)
    h = endurance_history([(0, 1.06), (5, 1.07)])
    assert _aerobic.colour(h, day(5), 6.5, 2.0, base) == "green"
    assert _aerobic.colour(h, day(5), 4.0, 2.0, base) == "grey"
    assert _aerobic.colour(endurance_history([(0, 1.01), (5, 1.07)]), day(5), 6.5, 2.0, base) == "grey"
    assert _aerobic.colour(endurance_history([(0, 0.95), (5, 0.96)]), day(5), -4.5, 0.0, base) == "red"
    assert _aerobic.colour(h, day(5), None, 2.0, base) is None


def _on(h: History, key: str, n: int):
    return _markers.marker(_markers.series(h, key), key, day(n))["on"]


def test_recovery_markers_compare_the_7_day_average_with_the_4_weeks_before_for_3_days_running():
    h = history({0: 1})
    h.health = {day(n): {"hrv": 60 + n % 5, "rhr": 50 + n % 3} for n in range(40)}
    assert (_on(h, "hrv", 25), _on(h, "rhr", 25)) == (None, None)
    assert (_on(h, "hrv", 34), _on(h, "rhr", 34)) == (0, 0)
    for n in range(35, 40):
        h.health[day(n)] = {"hrv": 40, "rhr": 60}
    assert _markers.outside(_markers.series(h, "hrv"), "hrv", day(35))
    assert (_on(h, "hrv", 36), _on(h, "rhr", 36)) == (0, 0)
    assert (_on(h, "hrv", 37), _on(h, "rhr", 37)) == (1, 1)
    sparse = history({0: 1})
    sparse.health = {day(n): {"hrv": 60, "rhr": 50} for n in range(40) if n < 33 or n == 39}
    assert (_on(sparse, "hrv", 39), _on(sparse, "rhr", 39)) == (None, None)


def test_sleep_marker_on_after_3_days_below_the_range_with_its_figures():
    h = history({0: 1})
    h.health = {day(n): {"sleep": 27000 + (n % 5) * 600} for n in range(40)}
    assert _on(h, "sleep", 25) is None and _on(h, "sleep", 34) == 0
    for n in range(35, 40):
        h.health[day(n)] = {"sleep": 18000}
    assert _on(h, "sleep", 36) == 0
    got = _markers.marker(_markers.series(h, "sleep"), "sleep", day(37))
    assert got["on"] == 1 and got["usual"] == 28200.0
    assert got["average_7d"] == round((4 * 27000 + 600 + 1200 + 1800 + 2400 + 3 * 18000) / 7, 1)


def test_sleep_marker_needs_5_nights_in_the_week_and_20_in_the_range():
    h = history({0: 1})
    h.health = {day(n): {"sleep": 27000} for n in range(40) if n < 33 or n in (36, 37, 38, 39)}
    assert _on(h, "sleep", 39) is None
    h2 = history({0: 1})
    h2.health = {day(n): {"sleep": 27000} for n in range(40) if n % 2 or n >= 33}
    assert _on(h2, "sleep", 39) is None


def weights(before: float, after: float, start: int = 35) -> History:
    h = history({0: 1})
    h.weight = {day(n): before + (n % 3) * 0.1 for n in range(40)}
    for n in range(start, 40):
        h.weight[day(n)] = after
    return h


def test_weight_marker_down_and_up_after_3_days_on_the_same_side():
    down = weights(70.0, 68.0)
    assert _markers.weight_marker(down, day(38))["change"] == "none"
    got = _markers.weight_marker(down, day(39))
    assert got["change"] == "down" and got["usual"] == 70.1
    assert _markers.weight_marker(weights(70.0, 72.0), day(39))["change"] == "up"


def test_weight_marker_ignores_changes_under_1_percent_and_too_few_weigh_ins():
    assert _markers.weight_marker(weights(70.0, 69.6), day(39))["change"] == "none"
    sparse = weights(70.0, 68.0)
    for n in range(33, 38):
        sparse.weight.pop(day(n))
    assert _markers.weight_marker(sparse, day(39)) == {"average_7d": None, "usual": None, "change": None}


def test_breaks_from_a_long_gap_and_from_a_low_week_merge_where_they_touch():
    h = history({0: 50, 1: 50, 20: 50})
    assert _breaks.found(h, {}) == [(day(2), day(19))]
    rows = {day(n): {"usual_load": 300.0, "load_7d": 100.0 if 18 <= n <= 22 else 300.0} for n in range(14, 30)}
    assert _breaks.found(h, rows) == [(day(2), day(22))]


def test_eftp_is_95_percent_of_best_20_minutes_in_6_weeks():
    h = history({0: 1})
    h.best_20min = [(day(0), 300), (day(30), 260)]
    assert _days.estimated_ftp(h, day(30)) == {"value": 285, "from": day(0).isoformat()}
    assert _days.estimated_ftp(h, day(45)) == {"value": 247, "from": day(30).isoformat()}
    assert _days.estimated_ftp(h, day(80)) is None


def test_watts_at_set_hr_median_near_it_and_the_line_fit_fallback():
    assert _aerobic.watts_at([[140, 200]] * 3 + [[142, 210]] * 2 + [[160, 300]], 141) == 200
    line = [[130 + i, 150 + 5 * i] for i in range(12)]
    assert _aerobic.watts_at(line, 150) == 250
    assert _aerobic.watts_at([[140, 200]] * 4, 141) is None


def test_set_hr_is_the_override_or_the_middle_of_z2():
    assert _aerobic.set_hr_on(135, 186) == 135
    assert _aerobic.set_hr_on(None, None) is None
    assert _aerobic.set_hr_on(None, 186) is not None


def test_suggested_hr_after_five_rides():
    h = history({0: 1})
    h.endurance = [EnduranceRide(day(n), 1.0, [[130, 150], [134, 160]]) for n in range(4)]
    assert _aerobic.suggested_hr(h) is None
    h.endurance.append(EnduranceRide(day(5), 1.0, [[132, 150]]))
    assert _aerobic.suggested_hr(h) == 132


def test_vo2max_series_reads_stored_best_efforts_not_bundles(monkeypatch):
    from cyclotron.trends import _progress

    rows = [
        {"activity_id": 1, "local_date": "2026-11-01", "watts": 300, "weight_kg": 75.0},
        {"activity_id": 1, "local_date": "2026-11-02", "watts": 250, "weight_kg": None},
        {"activity_id": 2, "local_date": "2026-11-03", "watts": 400, "weight_kg": 75.0},  # hidden activity
    ]
    monkeypatch.setattr(_progress.activities, "list", lambda a, end=None: [{"id": 1}])
    monkeypatch.setattr(
        _progress.analysis, "best_efforts", lambda a, seconds, start, end: rows if seconds == 300 else []
    )
    monkeypatch.setattr(_progress.analysis, "bundle", lambda *a: (_ for _ in ()).throw(AssertionError("bundle read")))
    out = _progress.vo2max_series(1, date(2026, 11, 5))
    assert out[0]["value"] == round(16.6 + 8.87 * 4.0, 1) and out[0]["date"] == "2026-11-01"
    assert all(row["watts"] == 300 for row in out)  # the hidden 400 W effort never counts
