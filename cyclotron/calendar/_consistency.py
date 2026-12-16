"""4-week plan consistency over the last 4 full Monday-to-Sunday weeks (Progress & Milestone 3)."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.calendar import _view

WEEKS = 4


def consistency(athlete_id: int, today: date) -> dict:
    """Plan consistency over the last 4 full Monday-to-Sunday weeks (current week excluded).

    A planned session is done only when matched to a ride (Session.activity_id); an unmatched ride on another day
    counts as missed. When there are no planned sessions in those 4 weeks, returns has_plan=False with 4-week riding
    fallback figures (rides, seconds, active_weeks) from activities.list.
    """
    this_monday = today - timedelta(days=today.weekday())
    end = this_monday - timedelta(days=1)
    start = this_monday - timedelta(days=WEEKS * 7)
    planned_sessions = _view.sessions(athlete_id, start, end, today)
    planned = len(planned_sessions)
    if planned > 0:
        done = sum(1 for s in planned_sessions if s.activity_id is not None)
        return {
            "has_plan": True,
            "done": done,
            "planned": planned,
            "pct": round(done / planned * 100),
            "start": start.isoformat(),
            "end": end.isoformat(),
        }
    rides = [
        a
        for a in activities.list(athlete_id, start=start.isoformat(), end=end.isoformat())
        if a.get("sport") == "cycling"
    ]
    seconds = sum(float(r.get("timer_s") or 0) for r in rides)
    active_weeks = len({(date.fromisoformat(r["local_date"]) - start).days // 7 for r in rides})
    return {
        "has_plan": False,
        "done": 0,
        "planned": 0,
        "pct": None,
        "rides": len(rides),
        "seconds": round(seconds),
        "active_weeks": active_weeks,
        "weeks": WEEKS,
        "start": start.isoformat(),
        "end": end.isoformat(),
    }
