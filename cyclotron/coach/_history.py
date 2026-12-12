"""The whole-history part of a package (v1 coach_package._history): longest activities, the last one as long as
this, biggest weeks by load and the highest fitness line, all of the same sport and before this activity."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.trends import api as trends

HISTORY_TOP = 3  # v1 coach_package
COMPARABLE_SHARE = 0.9  # v1: "last comparable" is the last activity at least 90% as long


def history(athlete_id: int, item: dict) -> dict:
    before = [a for a in activities.list(athlete_id, end=item["local_date"])
              if a["sport"] == item["sport"] and a["start_utc"] < item["start_utc"] and a.get("timer_s")]  # fmt: skip
    longest = sorted(before, key=lambda a: -a["timer_s"])[:HISTORY_TOP]
    share = (item.get("timer_s") or 0) * COMPARABLE_SHARE
    last = next((a for a in before if a["timer_s"] >= share), None) if item.get("timer_s") else None
    weeks: dict[date, float] = {}
    for a in before:
        found = analysis.bundle(athlete_id, a["id"])
        trimp = sum((b.get("hr") or {}).get("trimp") or 0 for b in found)
        if trimp:
            day = date.fromisoformat(a["local_date"])
            monday = day - timedelta(days=day.weekday())
            weeks[monday] = weeks.get(monday, 0.0) + trimp
    out = {
        "longest": [
            {"date": a["local_date"], "timer_s": a["timer_s"], "distance_m": a.get("distance_m")} for a in longest
        ],  # fmt: skip
        "last_as_long": last["local_date"] if last else None,
        "biggest_weeks": [
            {"week_of": m.isoformat(), "trimp": round(t, 1)}
            for m, t in sorted(weeks.items(), key=lambda kv: -kv[1])[:HISTORY_TOP]
        ],  # fmt: skip
    }
    if item["sport"] == "cycling":
        end = date.fromisoformat(item["local_date"]) - timedelta(days=1)
        days = [d for d in trends.series(athlete_id, None, end) if d.get("fitness_line") is not None]
        peak = max(days, key=lambda d: d["fitness_line"], default=None)
        out["fitness_line_peak"] = {"date": peak["date"], "pct": peak["fitness_line"]} if peak else None
    return out
