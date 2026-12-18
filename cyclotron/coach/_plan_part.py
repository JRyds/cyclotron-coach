"""The plan section of a coach package (M3 slice 3; attached in slice 5)."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.coach import _roadmap
from cyclotron.science import api as science
from cyclotron.trends import api as trends

LOOKBACK_DAYS = 42
RIDE_HISTORY_WEEKS = 6
MIN_WEEK_RIDE_MINUTES = 60  # our own floor so a rider back from a gap can still ride
MAX_WEEK_RIDE_FACTOR = 1.5  # our own cap (methods.md "well above")
FTP_CHECK_FACTOR = 1.2  # our own: flag when FTP in force > 1.2x rides estimate
HARD_EFFORT_KINDS = ("vo2max", "anaerobic")


def _ride_entry(athlete_id: int, item: dict) -> tuple[dict, dict]:
    found = analysis.bundle(athlete_id, item["id"])
    b = found[0] if found else {}
    cyc, hr = b.get("cycling") or {}, b.get("hr") or {}
    given = activities.get_input(athlete_id, item["id"])
    intent = activities.LABEL_NAMES.get(given.get("label")) or analysis.kind(athlete_id, item["id"])
    timer_s = item.get("timer_s")
    entry = {
        "id": item["id"],
        "date": item["local_date"],
        "intent": intent,
        "minutes": round(timer_s / 60) if timer_s is not None else None,
        "load": {"tss": cyc.get("tss"), "trimp": hr.get("trimp")},
        "rpe": given.get("rpe"),
    }
    return entry, b


def _ride_above_threshold(bundle: dict) -> bool | None:
    """Whether one ride counts as having Above threshold work, or None if no figure is stored.

    This 60-second, 105% line is our own rule (built from the app's effort finder), not a published one.
    No published minimum exists. Only the count of about two hard sessions a week is sourced
    (Stöggl and Sperlich 2015).
    - Power + FTP ride: at least one stored effort of kind 'vo2max' or 'anaerobic' (30 s power >= 95% FTP
      for >= 60 s, average > 105% FTP; sprints do not count).
    - Without power (or without an FTP): HR bands['above_s'] >= 60 s (EFFORT_MIN_S; >= 90% max HR).
    """
    bands = bundle.get("bands")
    cycling = bundle.get("cycling") or {}
    efforts = cycling.get("efforts")
    has_power_ftp = (
        (isinstance(bands, dict) and bands.get("basis") == "power")
        or bool(cycling.get("ftp_used_w") and (cycling.get("power_zones") or cycling.get("np_w")))
        or bool(efforts)
    )
    if has_power_ftp and isinstance(efforts, list):
        return any(e.get("kind") in HARD_EFFORT_KINDS for e in efforts)
    if isinstance(bands, dict) and bands.get("basis") == "hr":
        return (bands.get("above_s") or 0) >= science.EFFORT_MIN_S
    return None


def _above_threshold_count(week_rides: list[tuple[dict, dict]]) -> int | None:
    """Count one ISO week's rides with a real Above threshold effort; None when no ride has either figure."""
    if not week_rides:
        return 0
    checked = [flag for _, bundle in week_rides if (flag := _ride_above_threshold(bundle)) is not None]
    if not checked:
        return None
    return sum(1 for flag in checked if flag)


def _ride_minutes_by_week(athlete_id: int, day: date) -> dict[str, int]:
    """Cycling minutes per ISO week for the 6 weeks before the current week plus the current week (hidden excluded)."""
    current_monday = day - timedelta(days=day.weekday())
    week_starts = [current_monday - timedelta(weeks=n) for n in range(RIDE_HISTORY_WEEKS, -1, -1)]
    first_iso, day_iso = week_starts[0].isoformat(), day.isoformat()
    raw = [a for a in activities.list(athlete_id, start=first_iso, end=day_iso) if a.get("sport") == "cycling"]
    seconds_by_week: dict[str, float] = {m.isoformat(): 0.0 for m in week_starts}
    for item in raw:
        ride_day = date.fromisoformat(item["local_date"])
        monday_iso = (ride_day - timedelta(days=ride_day.weekday())).isoformat()
        if monday_iso in seconds_by_week:
            seconds_by_week[monday_iso] += item.get("timer_s") or 0
    return {k: round(v / 60) for k, v in seconds_by_week.items()}


def ftp_check_for(athlete_id: int, day: date) -> dict:
    """Check whether the FTP in force is well above what rides show (> 1.2x trends estimated_ftp)."""
    ftp_entry = athletes.values_on(athlete_id, day).get("ftp")
    ftp_val = round(ftp_entry["value"]) if ftp_entry else None
    tday = trends.day(athlete_id, day) or {}
    est = tday.get("estimated_ftp")
    from_rides = est["value"] if isinstance(est, dict) and est.get("value") is not None else None
    on = bool(ftp_val is not None and from_rides is not None and ftp_val > FTP_CHECK_FACTOR * from_rides)
    return {"on": on, "ftp": ftp_val, "from_rides": from_rides}


def plan_part(athlete_id: int, day: date) -> dict:
    """Calendar and recent-ride context for planning calls."""
    win_start, win_end = calendar.window(day)
    lookback = day - timedelta(days=LOOKBACK_DAYS)
    current_monday = day - timedelta(days=day.weekday())
    week_start = current_monday.isoformat()
    day_iso = day.isoformat()

    sessions = [
        {
            "id": s.id,
            "date": s.local_date,
            "name": s.name,
            "intent": s.intent,
            "planned_minutes": round(s.planned_s / 60) if s.planned_s else 0,
            "source": s.source,
            "matched_ride_id": s.activity_id,
            "missed": s.missed,
        }
        for s in calendar.sessions(athlete_id, lookback, win_end, day)
    ]

    notes = [
        {"id": n["id"], "date": n["local_date"], "title": n["title"], "note": n["note"]}
        for n in calendar.notes(athlete_id, win_start, win_end)
    ]

    raw_rides = [
        a for a in activities.list(athlete_id, start=lookback.isoformat(), end=day_iso) if a.get("sport") == "cycling"
    ]
    rides_with_bundles = [_ride_entry(athlete_id, a) for a in raw_rides]
    week_rides = [(entry, bundle) for entry, bundle in rides_with_bundles if week_start <= entry["date"] <= day_iso]

    minutes_by_week = _ride_minutes_by_week(athlete_id, day)
    max_week_minutes = max(
        MIN_WEEK_RIDE_MINUTES, round(MAX_WEEK_RIDE_FACTOR * max(minutes_by_week.values(), default=0))
    )

    above_by_week: dict[str, int | None] = {}
    wk = win_start - timedelta(days=win_start.weekday())
    while wk <= win_end:
        wk_iso = wk.isoformat()
        above_by_week[wk_iso] = _above_threshold_count(week_rides) if wk == current_monday else 0
        wk += timedelta(weeks=1)

    library = [{"id": w.id, "name": w.workout.name, "intent": w.workout.intent} for w in calendar.workouts(athlete_id)]
    erg_on = bool(athletes.settings_on(athlete_id, day).get("erg"))

    return {
        "window": {"from": win_start.isoformat(), "to": win_end.isoformat()},
        "sessions": sessions,
        "notes": notes,
        "rides": [entry for entry, _ in rides_with_bundles],
        "library_workouts": library,
        "archetypes": calendar.archetype_menu(erg_on),
        "roadmap": _roadmap.for_plan(athlete_id, day),
        "base_change_id": calendar.latest_change_id(athlete_id),
        "ride_minutes_by_week": minutes_by_week,
        "max_week_ride_minutes": max_week_minutes,
        "above_threshold_rides_by_week": above_by_week,
        "ftp_check": ftp_check_for(athlete_id, day),
    }
