"""What a sync does (D3 sections 3, 6 and 8): activities found and downloaded, stored, processed; health days
fetched kind by kind and missed days re-asked; then waiting figures filled and trends and the profile refreshed."""

from datetime import date, datetime, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import api as analysis
from cyclotron.athletes import api as athletes
from cyclotron.calendar import api as calendar
from cyclotron.dataprofile import api as dataprofile
from cyclotron.garmin import api as garmin
from cyclotron.health import api as health
from cyclotron.sync import _runs
from cyclotron.trends import api as trends

HISTORY_DAYS = 90  # v1 config.py: how far back the first sync goes
REASK_DAYS = 7  # D3 section 3 Choice: the window of the 7-day averages
WEIGH_IN_DAYS = 30  # v1: weigh-ins from the last 30 days each morning
HISTORY_CHUNK_DAYS = 30  # v1 sync.py: history is asked for in 30-day ranges


def today_for(athlete_id: int) -> date:
    return datetime.now(athletes.zone(athlete_id)).date()


def refresh_after(athlete_id: int, since: date | None) -> None:
    for redone in (analysis.catch_up(athlete_id), analysis.fill_waiting(athlete_id)):  # a new version, then waiting
        if redone and (since is None or redone < since):
            since = redone
    trends.refresh_from(athlete_id, since)
    dataprofile.refresh(athlete_id)


def catch_up_if_needed(athlete_id: int) -> bool:
    """Reprocess stored activities on an older PROCESSING_VERSION and refresh trends/profile when any changed."""
    redone = analysis.catch_up(athlete_id)
    if not redone:
        return False
    trends.refresh_from(athlete_id, redone)
    dataprofile.refresh(athlete_id)
    return True


def activities_pass(athlete_id: int, days: int | None = None) -> int | None:
    """Find, download, store and process new activities. Returns how many were stored, None if it failed."""
    today = today_for(athlete_id)
    stored_ids: list[int] = []
    earliest = None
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
            stored_ids.append(activity_id)
        note["text"] = f"{len(stored_ids)} new activities"
    if stored_ids:
        calendar.match(athlete_id, only=frozenset(stored_ids))
        refresh_after(athlete_id, earliest)
    else:
        catch_up_if_needed(athlete_id)
    return len(stored_ids) if note["ok"] else None


def _chunks(start: date, end: date):
    while start <= end:
        yield start, min(start + timedelta(days=HISTORY_CHUNK_DAYS - 1), end)
        start += timedelta(days=HISTORY_CHUNK_DAYS)


def health_pass(athlete_id: int, start: date, end: date, weigh_ins_from: date | None = None) -> bool | None:
    """Fetch each health kind on its own for the days still missing, in 30-day ranges, store the days and the
    weigh-ins (the last 30 days unless told). Returns True when the last day has every kind, None if it failed."""
    with _runs.run(athlete_id, "health") as note:
        found_days = set()
        for kind in garmin.HEALTH_KINDS:
            missing = garmin.missing_days(athlete_id, kind, start, end)
            if not missing:
                continue
            for first, last in _chunks(min(missing), end):
                for day, kinds in garmin.fetch_health(athlete_id, (kind,), first, last).items():
                    health.save_day(athlete_id, date.fromisoformat(day), kinds)
                    found_days.add(day)
        weigh_from = weigh_ins_from or max(start, end - timedelta(days=WEIGH_IN_DAYS))
        for first, last in _chunks(weigh_from, end):
            for response in garmin.fetch_weigh_ins(athlete_id, first, last):
                athletes.store_weigh_ins(athlete_id, response)
        note["text"] = f"{len(found_days)} days with readings"
    if found_days:
        refresh_after(athlete_id, min(date.fromisoformat(d) for d in found_days))
    if not note["ok"]:
        return None
    return all(not garmin.missing_days(athlete_id, k, end, end) for k in garmin.HEALTH_KINDS)


def history(athlete_id: int) -> None:
    """Once, when the key is saved: 90 days of activities and health. Runs again until both parts are in."""
    today = today_for(athlete_id)
    done_activities = activities_pass(athlete_id, HISTORY_DAYS)
    since = today - timedelta(days=HISTORY_DAYS)
    done_health = health_pass(athlete_id, since, today, weigh_ins_from=since)
    if done_activities is not None and done_health is not None:
        _runs.set_state(athlete_id, history_done=1)
