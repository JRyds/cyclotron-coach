"""Made-up rides."""

from functools import cache

from tests.fit_samples._base import SEMI, START, _at, _File, _timer


@cache
def ride(developer: bool = True, stamped_at_start: bool = False) -> bytes:
    """20 minutes outdoors with power, Rally-style pedal dynamics, GPS, balance and a developer field.
    stamped_at_start: the session's timestamp is its start time, as JP's Edge and Epix write it."""
    f = _File(developer=developer)
    f.add("device_info", timestamp=START, device_index=0, manufacturer="development", product=1)
    _timer(f, 0, "start")
    for s in range(1200):
        record = {
            "timestamp": _at(s),
            "power": 150,
            "heart_rate": 120,
            "cadence": 88,
            "distance": s * 8.0,
            "position_lat": round(39.47 * SEMI),
            "position_long": round(-0.38 * SEMI),
            "left_right_balance": 0x80 | 51,  # right leg, 51 %
            "left_power_phase": [10.0, 200.0],
            "left_power_phase_peak": [60.0, 150.0],
        }
        if developer:
            record["developer_fields"] = {1: 151}
        f.add("record", **record)
    _timer(f, 1200, "stop_all")
    f.add(
        "lap",
        timestamp=_at(1200),
        start_time=START,
        total_timer_time=1200.0,
        total_elapsed_time=1200.0,
        avg_power=150,
        lap_trigger="session_end",
    )
    f.add(
        "time_in_zone",
        timestamp=_at(1200),
        reference_mesg="session",
        reference_index=0,
        time_in_hr_zone=[0.0, 600.0, 600.0],
        hr_zone_high_boundary=[110, 130, 150],
    )
    session = {
        "timestamp": START if stamped_at_start else _at(1200),
        "start_time": START,
        "sport": "cycling",
        "sub_sport": "road",
        "total_timer_time": 1200.0,
        "total_elapsed_time": 1200.0,
        "total_distance": 9600.0,
        "avg_power": 150,
        "normalized_power": 152,
        "avg_heart_rate": 120,
        "avg_cadence": 88,
        "total_cycles": 1760,
        "left_right_balance": 0x8000 | 5100,  # right leg, 51.00 %
        "avg_left_power_phase": [10.0, 200.0, 190.0, 105.0],
        "start_position_lat": round(39.47 * SEMI),
        "first_lap_index": 0,
        "num_laps": 1,
    }
    if developer:
        session["developer_fields"] = {0: "made up"}
    f.add("session", **session)
    f.add("activity", timestamp=_at(1200), num_sessions=1, type="manual", local_timestamp=_at(1200 + 3600))
    return f.bytes()


@cache
def ride_with_stop() -> bytes:
    """10 minutes riding outdoors with a 2-minute stop after 5 minutes (timer stopped), moving GPS, speed, altitude,
    temperature, a 5-second stand and two gear changes, as an Edge with Rally pedals and AXS writes them."""
    f = _File()
    f.add("device_info", timestamp=START, device_index=0, manufacturer="garmin", product=4440, software_version=32.2)
    _timer(f, 0, "start")
    riding = [*range(0, 300), *range(420, 720)]
    for s in riding:
        f.add(
            "record",
            timestamp=_at(s),
            power=200 if 100 <= s < 110 else 120,
            heart_rate=130,
            cadence=85,
            distance=float(s * 7),
            enhanced_speed=7.0,
            enhanced_altitude=10.0 + (s % 60) / 10,
            temperature=20 if s < 300 else 22,
            position_lat=round((39.47 + s / 100000) * SEMI),
            position_long=round(-0.38 * SEMI),
        )
    _timer(f, 300, "stop_all")
    _timer(f, 420, "start")
    # Garmin's rider_position: 0 seated, 1 standing, 3 transition to standing (not standing).
    f.add("event", timestamp=_at(50), event="rider_position_change", event_type="marker", data=3)
    f.add("event", timestamp=_at(52), event="rider_position_change", event_type="marker", data=1)
    f.add("event", timestamp=_at(57), event="rider_position_change", event_type="marker", data=0)
    # Gear changes: data packs rear gear number, rear teeth, front gear number, front teeth (one byte each).
    f.add(
        "event", timestamp=_at(0), event="rear_gear_change", event_type="marker", data=6 | 19 << 8 | 1 << 16 | 46 << 24
    )
    f.add(
        "event",
        timestamp=_at(500),
        event="rear_gear_change",
        event_type="marker",
        data=8 | 15 << 8 | 1 << 16 | 46 << 24,
    )
    _timer(f, 720, "stop_all")
    f.add("lap", timestamp=_at(300), start_time=START, total_timer_time=300.0, total_distance=2100.0,
          avg_power=124, lap_trigger="manual")  # fmt: skip
    f.add("lap", timestamp=_at(720), start_time=_at(420), total_timer_time=300.0, total_distance=2100.0,
          avg_power=120, lap_trigger="session_end")  # fmt: skip
    f.add(
        "session",
        timestamp=_at(720),
        start_time=START,
        sport="cycling",
        sub_sport="road",
        total_timer_time=600.0,
        total_elapsed_time=720.0,
        total_distance=4200.0,
        enhanced_avg_speed=7.0,
        enhanced_max_speed=7.0,
        total_ascent=12,
        avg_power=122,
        max_power=200,
        normalized_power=125,
        avg_heart_rate=130,
        max_heart_rate=130,
        total_calories=150,
        time_standing=5.0,
        stand_count=1,
        avg_power_position=[121, 200],
        first_lap_index=0,
        num_laps=2,
    )
    f.add("activity", timestamp=_at(720), num_sessions=1, type="manual", local_timestamp=_at(720 + 3600))
    return f.bytes()


@cache
def workout_ride() -> bytes:
    """An indoor ride that followed a two-step power workout; each lap points at its step."""
    f = _File()
    f.add("workout", wkt_name="Made-up ramp", sport="cycling", num_valid_steps=2)
    f.add(
        "workout_step",
        message_index=0,
        duration_type="time",
        duration_value=300000,
        target_type="power",
        custom_target_value_low=1100,
        custom_target_value_high=1150,
        intensity="warmup",
        notes="Easy spin",
    )
    f.add(
        "workout_step",
        message_index=1,
        duration_type="time",
        duration_value=180000,
        target_type="power",
        custom_target_value_low=95,
        custom_target_value_high=105,
        intensity="active",
    )
    _timer(f, 0, "start")
    for s in range(480):
        f.add("record", timestamp=_at(s), power=100 if s < 300 else 140, heart_rate=110)
    _timer(f, 480, "stop_all")
    for i, (begin, end) in enumerate(((0, 300), (300, 480))):
        f.add(
            "lap",
            timestamp=_at(end),
            start_time=_at(begin),
            total_timer_time=float(end - begin),
            wkt_step_index=i,
            lap_trigger="time",
        )
    f.add(
        "session",
        timestamp=_at(480),
        start_time=START,
        sport="cycling",
        sub_sport="indoor_cycling",
        total_timer_time=480.0,
        num_laps=2,
        first_lap_index=0,
    )
    f.add("activity", timestamp=_at(480), num_sessions=1, local_timestamp=_at(480 + 3600))
    return f.bytes()


def ride_from(power: list, hr: list, stop_at: int | None = None, stop_s: int = 0) -> bytes:
    """An indoor ride from given second-by-second power and heart rate (made up), for steady blocks and TRIMP.
    stop_at: a timer stop of stop_s seconds after that many seconds of riding. The activity message puts local
    time an hour ahead of UTC."""
    f = _File()
    _timer(f, 0, "start")
    clock = 0
    for s, (w, h) in enumerate(zip(power, hr, strict=True)):
        if stop_at is not None and s == stop_at:
            _timer(f, clock, "stop_all")
            clock += stop_s
            _timer(f, clock, "start")
        record = {"timestamp": _at(clock), "power": w}
        if h is not None:
            record["heart_rate"] = h
        f.add("record", **record)
        clock += 1
    _timer(f, clock, "stop_all")
    timer = float(len(power))
    f.add("lap", timestamp=_at(clock), start_time=START, total_timer_time=timer, total_elapsed_time=float(clock),
          lap_trigger="session_end")  # fmt: skip
    f.add("session", timestamp=_at(clock), start_time=START, sport="cycling", sub_sport="indoor_cycling",
          total_timer_time=timer, total_elapsed_time=float(clock), first_lap_index=0, num_laps=1)  # fmt: skip
    f.add("activity", timestamp=_at(clock), num_sessions=1, type="manual", local_timestamp=_at(clock + 3600))
    return f.bytes()


@cache
def hilly_ride() -> bytes:
    """A made-up 40-minute road ride over set terrain, for the coach's timeline (D0136): 5 minutes flat, a 180 m
    bridge at 6% ridden at 250 W, 5 minutes flat, a 1.2 km climb at 5% at 160 W that the Edge's ClimbPro records
    (approach, start, complete), a 1.2 km descent at 5%, then flat to the end with a 4-minute timer stop. 7 m/s on
    the flat, 4 m/s uphill, 10 m/s down."""
    f = _File()
    _timer(f, 0, "start")
    # (seconds, speed m/s, grade %, power W) per stretch
    stretches = [(300, 7.0, 0.0, 120), (45, 4.0, 6.0, 250), (300, 7.0, 0.0, 120), (300, 4.0, 5.0, 160),
                 (120, 10.0, -5.0, 0), (1335, 7.0, 0.0, 115)]  # fmt: skip
    clock, timer, distance, altitude = 0, 0, 0.0, 20.0
    climb_start = climb_end = None
    for n, (seconds, speed, grade, power) in enumerate(stretches):
        if n == 3:
            climb_start = clock
        for _ in range(seconds):
            if timer == 1800:  # a stop on the last flat
                _timer(f, clock, "stop_all")
                clock += 240
                _timer(f, clock, "start")
            f.add("record", timestamp=_at(clock), power=power, heart_rate=130 + power // 10, cadence=85,
                  distance=round(distance, 2), enhanced_speed=speed, enhanced_altitude=round(altitude, 2),
                  temperature=18, position_lat=round((39.47 + distance / 111000) * SEMI),
                  position_long=round(-0.38 * SEMI))  # fmt: skip
            distance += speed
            altitude += speed * grade / 100
            clock += 1
            timer += 1
        if n == 3:
            climb_end = clock
    f.add("climb_pro", timestamp=_at(climb_start - 20), climb_pro_event="approach", climb_number=1,
          climb_category=1, current_dist=float(distance))  # fmt: skip
    f.add("climb_pro", timestamp=_at(climb_start), climb_pro_event="start", climb_number=1, climb_category=1,
          current_dist=float(distance))  # fmt: skip
    f.add("climb_pro", timestamp=_at(climb_end), climb_pro_event="complete", climb_number=1, climb_category=1,
          current_dist=float(distance))  # fmt: skip
    _timer(f, clock, "stop_all")
    f.add("lap", timestamp=_at(clock), start_time=START, total_timer_time=float(timer),
          total_elapsed_time=float(clock), total_distance=distance, lap_trigger="session_end")  # fmt: skip
    f.add("session", timestamp=_at(clock), start_time=START, sport="cycling", sub_sport="road",
          total_timer_time=float(timer), total_elapsed_time=float(clock), total_distance=distance,
          avg_power=125, normalized_power=135, avg_heart_rate=142, max_heart_rate=155, total_ascent=69,
          first_lap_index=0, num_laps=1)  # fmt: skip
    f.add("activity", timestamp=_at(clock), num_sessions=1, type="manual", local_timestamp=_at(clock + 3600))
    return f.bytes()
