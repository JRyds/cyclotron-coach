"""What a sync does (D3 sections 3, 6 and 8): activities found and downloaded, stored, processed; health days
fetched kind by kind and missed days re-asked; then waiting figures filled and trends and the profile refreshed."""

from datetime import date, datetime, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.dataprofile import api as dataprofile
from cyclotron.garmin import api as garmin
from cyclotron.health import api as health
from cyclotron.sync import _runs
from cyclotron.trends import api as trends

HISTORY_DAYS = 90  # v1 config.py: how far back the first sync goes
REASK_DAYS = 7  # D3 section 3 Choice: the window of the 7-day averages
WEIGH_IN_DAYS = 30  # v1: weigh-ins from the last 30 days each morning


def today_for(athlete_id: int) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def _refresh(athlete_id: int, since: date | None) -> None:
    filled = analysis.fill_waiting(athlete_id)
    if filled and (since is None or filled < since):
        since = filled
    trends.refresh_from(athlete_id, since)
    dataprofile.refresh(athlete_id)


def activities_pass(athlete_id: int, days: int | None = None) -> int | None:
    """Find, download, store and process new activities. Returns how many were stored, None if it failed."""
    today = today_for(athlete_id)
    stored, earliest = 0, None
    with _runs.run(athlete_id, "activities") as note:
        garmin.search_activities(athlete_id, today, days) if days else garmin.search_activities(athlete_id, today)
        for found in garmin.download_pending(athlete_id):
            activity_id = activities.add_from_fit(athlete_id, found["garmin_activity_id"], found["fit_path"],
                                                  found["summary"])  # fmt: skip
            if activity_id is None:
                continue
            analysis.process(athlete_id, activity_id)
            day = date.fromisoformat(activities.get(athlete_id, activity_id)["local_date"])
            earliest = min(earliest, day) if earliest else day
            stored += 1
        note["text"] = f"{stored} new activities"
    if stored:
        _refresh(athlete_id, earliest)
    return stored if note["ok"] else None


def health_pass(athlete_id: int, start: date, end: date) -> bool | None:
    """Fetch each health kind on its own for the days still missing, store the days and the weigh-ins.
    Returns True when the last day has every kind, None if it failed."""
    with _runs.run(athlete_id, "health") as note:
        found_days = set()
        for kind in garmin.HEALTH_KINDS:
            missing = garmin.missing_days(athlete_id, kind, start, end)
            if not missing:
                continue
            for day, kinds in garmin.fetch_health(athlete_id, (kind,), min(missing), end).items():
                health.save_day(athlete_id, date.fromisoformat(day), kinds)
                found_days.add(day)
        for response in garmin.fetch_weigh_ins(athlete_id, max(start, end - timedelta(days=WEIGH_IN_DAYS)), end):
            athletes.store_weigh_ins(athlete_id, response)
        note["text"] = f"{len(found_days)} days with readings"
    if found_days:
        _refresh(athlete_id, min(date.fromisoformat(d) for d in found_days))
    if not note["ok"]:
        return None
    return all(not garmin.missing_days(athlete_id, k, end, end) for k in garmin.HEALTH_KINDS)


def history(athlete_id: int) -> None:
    """Once, when the key is saved: 90 days of activities and health. Runs again until both parts are in."""
    today = today_for(athlete_id)
    done_activities = activities_pass(athlete_id, HISTORY_DAYS)
    done_health = health_pass(athlete_id, today - timedelta(days=HISTORY_DAYS), today)
    if done_activities is not None and done_health is not None:
        _runs.set_state(athlete_id, history_done=1)
