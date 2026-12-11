"""Made-up runs and walks."""

from functools import cache

from tests.fit_samples._base import SEMI, START, _at, _File, _timer


@cache
def run() -> bytes:
    """10 minutes running with running dynamics. Cadence here is strides a minute (FIT's running cadence)."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(600):
        f.add(
            "record",
            timestamp=_at(s),
            heart_rate=150,
            cadence=82,
            vertical_oscillation=85.0,
            stance_time=250.0,
            distance=s * 3.0,
        )
    _timer(f, 600, "stop_all")
    f.add(
        "session",
        timestamp=_at(600),
        start_time=START,
        sport="running",
        sub_sport="generic",
        total_timer_time=600.0,
        total_distance=1800.0,
        avg_cadence=82,
        total_cycles=820,
        avg_vertical_oscillation=85.0,
        avg_stance_time=250.0,
        avg_heart_rate=150,
    )
    f.add("activity", timestamp=_at(600), num_sessions=1, local_timestamp=_at(600 + 3600))
    return f.bytes()


@cache
def run_outdoors() -> bytes:
    """A 10-minute watch run outdoors with a chest strap's running dynamics, wrist power, GPS and two 5-minute laps,
    as an Epix with an HRM-Fit records it. Cadence is strides a minute with a fraction (77.5 is 155 steps a
    minute); step length is Connect's stride length; stance time balance is the left side's share."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(600):
        f.add(
            "record",
            timestamp=_at(s),
            heart_rate=140 if s < 300 else 165,
            cadence=77,
            fractional_cadence=0.5,
            enhanced_speed=2.5,  # 6:40 /km
            enhanced_altitude=10.0 + s / 100,
            distance=s * 2.5,
            power=200 if s < 300 else 220,
            step_length=960.0,
            vertical_oscillation=85.0,
            vertical_ratio=8.8,
            stance_time=316.0,
            stance_time_balance=49.3,
            position_lat=round((39.44 + s / 100000) * SEMI),
            position_long=round(-0.36 * SEMI),
        )
    _timer(f, 600, "stop_all")
    for n, (first, hr) in enumerate(((0, 140), (300, 165))):
        f.add("lap", timestamp=_at(first + 300), start_time=_at(first), total_timer_time=300.0,
              total_distance=750.0, enhanced_avg_speed=2.5, avg_grade_adjusted_speed=2.53, enhanced_max_speed=2.9,
              avg_heart_rate=hr, max_heart_rate=hr, avg_power=200 + 20 * n, max_power=240, avg_cadence=77,
              avg_fractional_cadence=0.5, max_cadence=81, avg_step_length=960.0, avg_vertical_oscillation=85.0,
              avg_vertical_ratio=8.8, avg_stance_time=316.0, avg_stance_time_balance=49.0, total_ascent=3,
              total_fractional_ascent=0.5, sport="running",
              lap_trigger="distance" if n == 0 else "session_end")  # fmt: skip
    f.add(
        "session",
        timestamp=_at(600),
        start_time=START,
        sport="running",
        sub_sport="generic",
        total_timer_time=600.0,
        total_elapsed_time=600.0,
        total_distance=1500.0,
        total_calories=140,
        enhanced_avg_speed=2.5,
        enhanced_max_speed=2.9,
        avg_grade_adjusted_speed=2.52,
        avg_heart_rate=152,
        max_heart_rate=165,
        avg_power=210,
        max_power=240,
        avg_cadence=77,
        avg_fractional_cadence=0.5,
        max_cadence=81,
        total_cycles=1165,
        avg_step_length=960.0,
        avg_vertical_oscillation=85.0,
        avg_vertical_ratio=8.8,
        avg_stance_time=316.0,
        avg_stance_time_balance=49.3,
        total_ascent=6,
        total_fractional_ascent=0.97,
        total_descent=0,
        first_lap_index=0,
        num_laps=2,
    )
    f.add("activity", timestamp=_at(600), num_sessions=1, local_timestamp=_at(600 + 3600))
    return f.bytes()


@cache
def walk_with_pause() -> bytes:
    """Smart recording (a record every 6 s) with a 2-minute pause in the middle."""
    f = _File()
    _timer(f, 0, "start")
    times = list(range(0, 300, 6)) + list(range(420, 720, 6))
    for s in times:
        f.add("record", timestamp=_at(s), heart_rate=95, cadence=55, distance=s * 1.3)
    _timer(f, 300, "stop")
    _timer(f, 420, "start")
    _timer(f, 720, "stop_all")
    f.add(
        "session",
        timestamp=_at(720),
        start_time=START,
        sport="walking",
        total_timer_time=600.0,
        total_elapsed_time=720.0,
        total_cycles=550,
    )
    f.add("activity", timestamp=_at(720), num_sessions=1, local_timestamp=_at(720 + 3600))
    return f.bytes()


@cache
def walk_outdoors() -> bytes:
    """A 10-minute watch walk outdoors, as an Epix records it: speed, altitude, GPS, cadence as strides a minute
    with a fraction, steps as strides, ascent with its fractional part, and a 4-minute standstill (timer running)."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(0, 900, 3):
        standing = 300 <= s < 540
        f.add(
            "record",
            timestamp=_at(s),
            heart_rate=100,
            cadence=0 if standing else 55,
            enhanced_speed=0.0 if standing else 1.25,  # 1.25 m/s is 13:20 /km
            enhanced_altitude=20.0 + s / 100,
            position_lat=round((39.47 + s / 100000) * SEMI),
            position_long=round(-0.38 * SEMI),
        )
    _timer(f, 900, "stop_all")
    f.add("lap", timestamp=_at(900), start_time=START, total_timer_time=900.0, total_distance=825.0,
          enhanced_avg_speed=0.917, avg_cadence=45, avg_fractional_cadence=0.5, total_ascent=8,
          total_fractional_ascent=0.75, lap_trigger="session_end")  # fmt: skip
    f.add(
        "session",
        timestamp=_at(900),
        start_time=START,
        sport="walking",
        total_timer_time=900.0,
        total_elapsed_time=900.0,
        total_distance=825.0,
        enhanced_avg_speed=0.917,
        enhanced_max_speed=1.25,
        avg_cadence=45,
        avg_fractional_cadence=0.5,
        max_cadence=60,
        total_cycles=550,
        total_ascent=8,
        total_fractional_ascent=0.75,
        total_calories=60,
        first_lap_index=0,
        num_laps=1,
    )
    f.add("activity", timestamp=_at(900), num_sessions=1, local_timestamp=_at(900 + 3600))
    return f.bytes()
