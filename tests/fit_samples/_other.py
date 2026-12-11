"""Made-up strength sessions, a pool swim, a multisport file and files the reader must refuse or skip."""

from functools import cache

from tests.fit_samples._base import START, _at, _File, _timer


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
