"""The plan section of a coach package (M3 slice 3; attached in slice 5)."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.calendar import api as calendar

LOOKBACK_DAYS = 14


def _ride_entry(athlete_id: int, item: dict) -> tuple[dict, dict | None]:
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
    return entry, b.get("bands")


def _above_threshold_count(week_rides: list[tuple[dict, dict | None]]) -> int | None:
    """Count this ISO week's rides with stored bands.above_s > 0; None if rides exist without stored bands."""
    if not week_rides:
        return 0
    with_bands = [bands for _, bands in week_rides if bands is not None]
    if not with_bands:
        return None
    return sum(1 for bands in with_bands if (bands.get("above_s") or 0) > 0)


def plan_part(athlete_id: int, day: date) -> dict:
    """Calendar and recent-ride context for planning calls (kept out of activity/general packages until slice 5)."""
    win_start, win_end = calendar.window(day)
    lookback = day - timedelta(days=LOOKBACK_DAYS)
    week_start = (day - timedelta(days=day.weekday())).isoformat()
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
    rides_with_bands = [_ride_entry(athlete_id, a) for a in raw_rides]
    week_rides = [(entry, bands) for entry, bands in rides_with_bands if week_start <= entry["date"] <= day_iso]

    library = [{"id": w.id, "name": w.workout.name, "intent": w.workout.intent} for w in calendar.workouts(athlete_id)]

    return {
        "window": {"from": win_start.isoformat(), "to": win_end.isoformat()},
        "sessions": sessions,
        "notes": notes,
        "rides": [entry for entry, _ in rides_with_bands],
        "library_workouts": library,
        "base_change_id": calendar.latest_change_id(athlete_id),
        "this_week_above_threshold_rides": _above_threshold_count(week_rides),
    }
