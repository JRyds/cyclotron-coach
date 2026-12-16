"""Dated made-up FIT files on any calendar day (for tests that need real rides on specific dates)."""

from datetime import UTC, date, datetime, timedelta

from tests.fit_samples._base import _File


def ride_on(
    day: date,
    *,
    seconds: int = 1200,
    power: int = 150,
    hr: int = 120,
    distance_m: float | None = None,
    ascent_m: int = 0,
) -> bytes:
    """Outdoor cycling ride on `day` with steady power and heart rate."""
    t0 = datetime(day.year, day.month, day.day, 8, 0, tzinfo=UTC)
    dist = float(distance_m) if distance_m is not None else seconds * 8.0
    step_m = dist / max(seconds, 1)
    f = _File()
    f.add("event", timestamp=t0, event="timer", event_type="start", event_group=0)
    for s in range(seconds):
        f.add(
            "record",
            timestamp=t0 + timedelta(seconds=s),
            power=power,
            heart_rate=hr,
            cadence=85,
            distance=s * step_m,
        )
    end = t0 + timedelta(seconds=seconds)
    f.add("event", timestamp=end, event="timer", event_type="stop_all", event_group=0)
    f.add(
        "session",
        timestamp=end,
        start_time=t0,
        sport="cycling",
        sub_sport="generic",
        total_timer_time=float(seconds),
        total_elapsed_time=float(seconds),
        total_distance=dist,
        total_ascent=int(ascent_m),
        avg_power=power,
        avg_heart_rate=hr,
    )
    f.add("activity", timestamp=end, total_timer_time=float(seconds), num_sessions=1, type="manual")
    return f.bytes()


def walk_on(day: date, *, seconds: int = 1800, distance_m: float = 3000.0) -> bytes:
    """Outdoor walk on `day` for multi-sport YTD tests."""
    t0 = datetime(day.year, day.month, day.day, 10, 0, tzinfo=UTC)
    end = t0 + timedelta(seconds=seconds)
    f = _File()
    f.add("event", timestamp=t0, event="timer", event_type="start", event_group=0)
    f.add("record", timestamp=t0, heart_rate=100, distance=0.0)
    f.add("record", timestamp=end, heart_rate=105, distance=float(distance_m))
    f.add("event", timestamp=end, event="timer", event_type="stop_all", event_group=0)
    f.add(
        "session",
        timestamp=end,
        start_time=t0,
        sport="walking",
        sub_sport="generic",
        total_timer_time=float(seconds),
        total_elapsed_time=float(seconds),
        total_distance=float(distance_m),
        avg_heart_rate=102,
    )
    f.add("activity", timestamp=end, total_timer_time=float(seconds), num_sessions=1, type="manual")
    return f.bytes()
