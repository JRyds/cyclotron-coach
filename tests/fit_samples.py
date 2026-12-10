"""Made-up FIT files for the FIT reader and store tests, written with Garmin's own encoder (garmin-fit-sdk).
No real person's data: every value here is invented. Each function returns the file's bytes.

Covers design section 6: a ride with power, pedal dynamics and a developer field; an indoor workout ride; a
run with running dynamics (and an outdoor run as a watch and chest strap record it); a smart-recorded walk with a pause; a strength session with sets; a pool swim with
lengths; a multisport file; a cut-short file with no session; a sport code the profile doesn't name; a file
that isn't an activity.
"""

from datetime import UTC, datetime, timedelta
from functools import cache

from garmin_fit_sdk import Encoder, Profile

START = datetime(2026, 1, 5, 18, 0, tzinfo=UTC)
N = Profile["mesg_num"]
SEMI = 2**31 / 180  # semicircles per degree


def _at(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


class _File:
    def __init__(self, file_type: str = "activity", developer: bool = False):
        self.enc = Encoder()
        self.enc.on_mesg(
            N["FILE_ID"],
            {"type": file_type, "manufacturer": "development", "product": 1, "serial_number": 1, "time_created": START},
        )
        if developer:
            app = {"developer_data_index": 0, "application_id": list(range(16)), "application_version": 7}
            text = {
                "developer_data_index": 0,
                "field_definition_number": 0,
                "fit_base_type_id": 7,  # string
                "field_name": "note",
                "units": "",
            }
            number = {
                "developer_data_index": 0,
                "field_definition_number": 1,
                "fit_base_type_id": 132,  # uint16
                "field_name": "made_up_power",
                "units": "watts",
                "native_mesg_num": N["RECORD"],
                "native_field_num": 7,  # record.power
            }
            self.enc.on_mesg(N["DEVELOPER_DATA_ID"], app)
            self.enc.on_mesg(N["FIELD_DESCRIPTION"], text)
            self.enc.on_mesg(N["FIELD_DESCRIPTION"], number)
            self.enc.add_developer_field(0, app, text)
            self.enc.add_developer_field(1, app, number)

    def add(self, message: str, /, **values) -> "_File":
        self.enc.on_mesg(N[message.upper()], values)
        return self

    def bytes(self) -> bytes:
        return self.enc.close()


def _timer(f: _File, at: float, kind: str) -> None:
    f.add("event", timestamp=_at(at), event="timer", event_type=kind)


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


@cache
def strength() -> bytes:
    """Two active sets with a rest between, exercise categories as Garmin's codes."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(0, 300, 10):
        f.add("record", timestamp=_at(s), heart_rate=100)
    f.add("set", timestamp=_at(60), set_type="active", repetitions=10, weight=20.0, category=[0], duration=60.0)
    f.add("set", timestamp=_at(150), set_type="rest", duration=90.0)
    f.add("set", timestamp=_at(240), set_type="active", repetitions=8, weight=22.5, category=[0], duration=90.0)
    _timer(f, 300, "stop_all")
    f.add(
        "session",
        timestamp=_at(300),
        start_time=START,
        sport="training",
        sub_sport="strength_training",
        total_timer_time=300.0,
        total_cycles=18,
    )
    f.add("activity", timestamp=_at(300), num_sessions=1, local_timestamp=_at(300 + 3600))
    return f.bytes()


@cache
def strength_session() -> bytes:
    """A 10-minute watch strength session as an Epix records it: active and rest sets alternating, each active set
    with Garmin's three best guesses at the exercise (the first is its pick; 65534 is unknown): a weighted bench
    press, bodyweight sit-ups, a set the watch couldn't identify, and push-ups to finish (no rest after it)."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(0, 600, 5):
        f.add("record", timestamp=_at(s), heart_rate=110 if s < 300 else 140)
    sets = [  # (start, active seconds, rest seconds, reps, kg, categories)
        (0, 60.0, 90.0, 10, 40.0, [0, 9, 65534]),  # bench press, flye, unknown
        (150, 90.0, 60.0, 20, 0.0, [27, 6, 65534]),  # sit-up, crunch, unknown
        (300, 120.0, 60.0, 4, 0.0, [65534, 7, 0]),  # unknown first: not identified
        (480, 120.0, None, 12, 0.0, [22, 30, 65534]),  # push-up, triceps extension
    ]
    for start, active, rest, reps, kg, categories in sets:
        f.add("set", timestamp=_at(start), start_time=_at(start), set_type="active", duration=active,
              repetitions=reps, weight=kg, category=categories)  # fmt: skip
        if rest is not None:
            f.add("set", timestamp=_at(start + active), start_time=_at(start + active), set_type="rest", duration=rest)
    _timer(f, 600, "stop_all")
    f.add(
        "session",
        timestamp=_at(600),
        start_time=START,
        sport="training",
        sub_sport="strength_training",
        total_timer_time=600.0,
        total_elapsed_time=600.0,
        active_time=390.0,
        total_calories=80,
        avg_heart_rate=125,
        max_heart_rate=150,
        total_reps=46,
        total_cycles=46,
    )
    f.add("activity", timestamp=_at(600), num_sessions=1, local_timestamp=_at(600 + 3600))
    return f.bytes()


@cache
def strength_named_exercises() -> bytes:
    """Sets as Sofia's watch records them: a barbell deadlift named by its subtype at 0 kg, a squat and a row known
    only by category at 0 kg, then a loaded barbell deadlift."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(0, 400, 10):
        f.add("record", timestamp=_at(s), heart_rate=100)
    sets = [(0, 5, 0.0, [8], [0]), (100, 20, 0.0, [28], None), (200, 12, 0.0, [23], None), (300, 5, 60.0, [8], [0])]
    for start, reps, kg, category, subtype in sets:
        extra = {"category_subtype": subtype} if subtype else {}
        f.add("set", timestamp=_at(start), start_time=_at(start), set_type="active", duration=60.0, repetitions=reps,
              weight=kg, category=category, **extra)  # fmt: skip
        f.add("set", timestamp=_at(start + 60), start_time=_at(start + 60), set_type="rest", duration=40.0)
    _timer(f, 400, "stop_all")
    f.add("session", timestamp=_at(400), start_time=START, sport="training", sub_sport="strength_training",
          total_timer_time=400.0, total_elapsed_time=400.0, total_reps=42)  # fmt: skip
    f.add("activity", timestamp=_at(400), num_sessions=1, local_timestamp=_at(400 + 3600))
    return f.bytes()


@cache
def pool_swim() -> bytes:
    """Four 25 m lengths in a 25 m pool, one lap."""
    f = _File()
    _timer(f, 0, "start")
    for i in range(4):
        f.add(
            "length",
            timestamp=_at(30 * (i + 1)),
            start_time=_at(30 * i),
            total_elapsed_time=30.0,
            total_timer_time=30.0,
            length_type="active",
            swim_stroke="freestyle",
            total_strokes=18,
        )
    _timer(f, 120, "stop_all")
    f.add("lap", timestamp=_at(120), start_time=START, total_timer_time=120.0, num_lengths=4, first_length_index=0)
    f.add(
        "session",
        timestamp=_at(120),
        start_time=START,
        sport="swimming",
        sub_sport="lap_swimming",
        pool_length=25.0,
        total_timer_time=120.0,
        num_active_lengths=4,
    )
    f.add("activity", timestamp=_at(120), num_sessions=1, local_timestamp=_at(120 + 3600))
    return f.bytes()


@cache
def multisport() -> bytes:
    """A run then a ride in one file: two sessions, each with its own lap, the summaries at the end."""
    f = _File()
    _timer(f, 0, "start")
    for s in range(0, 600, 5):
        f.add("record", timestamp=_at(s), heart_rate=140, cadence=80)
    for s in range(600, 1200, 5):
        f.add("record", timestamp=_at(s), heart_rate=135, cadence=90, power=180)
    _timer(f, 1200, "stop_all")
    f.add("lap", timestamp=_at(599), start_time=START, total_timer_time=599.0, sport="running")
    f.add("lap", timestamp=_at(1200), start_time=_at(600), total_timer_time=600.0, sport="cycling")
    f.add(
        "session",
        timestamp=_at(599),
        start_time=START,
        sport="running",
        total_timer_time=599.0,
        first_lap_index=0,
        num_laps=1,
    )
    f.add(
        "session",
        timestamp=_at(1200),
        start_time=_at(600),
        sport="cycling",
        total_timer_time=600.0,
        first_lap_index=1,
        num_laps=1,
    )
    f.add("activity", timestamp=_at(1200), num_sessions=2, type="auto_multi_sport", local_timestamp=_at(4800))
    return f.bytes()


@cache
def cut_short() -> bytes:
    """Records and a sport message but no session or activity: a recording that never finished."""
    f = _File()
    f.add("sport", sport="cycling", sub_sport="road", name="Made up")
    _timer(f, 0, "start")
    for s in range(100, 400):
        f.add("record", timestamp=_at(s), power=120)
    return f.bytes()


@cache
def unnamed_sport_code() -> bytes:
    """A sport code Garmin's public profile doesn't name (200)."""
    f = _File()
    f.add("record", timestamp=START, heart_rate=100)
    f.add("session", timestamp=_at(60), start_time=START, sport=200, total_timer_time=60.0)
    return f.bytes()


@cache
def course_file() -> bytes:
    """A course file (file type 6), not an activity."""
    f = _File(file_type="course")
    f.add("record", timestamp=START, distance=0.0)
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
