"""What is asked of Garmin, and every download with its status (D3 section 3).

- Activities: each fetch searches the last 7 days (Choice, D3), skips known ids, and downloads every
  pending or failed file; a failed one is retried on every later fetch (v1 skipped it forever).
- Health: each kind is fetched on its own (resting HR, HRV and weigh-ins no longer wait for sleep, JP).
  A day Garmin has no data for is stored as empty, never estimated. Body Battery, stress, Sleep Score,
  VO2 max and Garmin's other estimates are not fetched (JP; annex Part B 11). Responses are kept whole.
"""

import json
from datetime import date, timedelta

from cyclotron.garmin import _client, _responses
from cyclotron.platform import api as platform

PAGE_SIZE = 100
HISTORY_CHUNK_DAYS = 30
WEIGH_IN_RANGE_DAYS = 30
SEARCH_DAYS = 7  # Choice (D3 section 3): finds an activity that reached Garmin late
KEY_EXPIRY_WARNING_DAYS = 7

# Range calls per kind (v1 RANGE_KINDS without Body Battery and stress). summary holds resting HR, the day's
# highest HR, steps and floors; sleep holds sleep time, overnight HR, breathing and SpO2.
RANGE_KINDS = {
    "sleep": lambda c, s, e: c.get_daily_sleep_summaries(s, e),
    "hrv": lambda c, s, e: c.get_daily_hrv_summaries(s, e),
    "summary": lambda c, s, e: c.get_daily_summaries(s, e),
}
DAY_KINDS = {
    "sleep": lambda c, d: c.get_daily_sleep(d),
    "hrv": lambda c, d: c.get_daily_hrv(d),
    "summary": lambda c, d: c.get_daily_summaries(d, d),
}


def set_key(athlete_id: int, key: str | None, expires: date | None) -> None:
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO garmin_links (athlete_id, key_encrypted, key_expires_date, added_utc) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (athlete_id) DO UPDATE SET key_encrypted = excluded.key_encrypted, "
            "key_expires_date = excluded.key_expires_date, added_utc = excluded.added_utc, last_error = NULL",
            (athlete_id, platform.encrypt(key) if key else None, expires.isoformat() if expires else None,
             platform.utc_now()),
        )  # fmt: skip


def _key(athlete_id: int) -> str | None:
    with platform.connect() as conn:
        row = conn.execute("SELECT key_encrypted FROM garmin_links WHERE athlete_id = ?", (athlete_id,)).fetchone()
    return platform.decrypt(row["key_encrypted"]) if row and row["key_encrypted"] else None


def _outcome(athlete_id: int, error: str | None) -> None:
    with platform.connect() as conn:
        if error:
            conn.execute("UPDATE garmin_links SET last_error = ? WHERE athlete_id = ?", (error, athlete_id))
        else:
            conn.execute(
                "UPDATE garmin_links SET last_ok_utc = ?, last_error = NULL WHERE athlete_id = ?",
                (platform.utc_now(), athlete_id),
            )


def run(athlete_id: int, work):
    """work(client) with the athlete's key; records the outcome. Raises when there is no key."""
    key = _key(athlete_id)
    if not key:
        raise LookupError("No Garmin key")
    try:
        result = _client.with_client(athlete_id, key, work)
    except Exception as exc:
        _outcome(athlete_id, _client.describe_error(exc))
        raise
    _outcome(athlete_id, None)
    return result


# ---------- activities ----------


def search_activities(athlete_id: int, today: date, days: int = SEARCH_DAYS) -> int:
    """Record activities Garmin lists from `days` ago to today that aren't known yet. Returns how many."""
    since = today - timedelta(days=days)

    def work(client):
        items, start = [], 0
        while True:
            page = _responses.as_list(
                client.search_activities(start=start, limit=PAGE_SIZE, start_date=since, end_date=today)
            )
            items += page
            if len(page) < PAGE_SIZE:
                return items
            start += PAGE_SIZE

    added = 0
    with platform.connect() as conn:
        for item in run(athlete_id, work):
            if not isinstance(item, dict) or item.get("activityId") is None:
                continue
            added += conn.execute(
                "INSERT INTO garmin_activity_files (athlete_id, garmin_activity_id, summary_json, start_utc, status) "
                "VALUES (?, ?, ?, ?, 'pending') ON CONFLICT DO NOTHING",
                (
                    athlete_id,
                    str(item["activityId"]),
                    json.dumps(item),
                    _responses.garmin_time(item.get("startTimeGMT")),
                ),
            ).rowcount
    return added


def download_pending(athlete_id: int) -> list[dict]:
    """Download every file not yet downloaded or that failed before. Returns the ones now on disk:
    {garmin_activity_id, fit_path, summary}. One failed download never stops the rest."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT garmin_activity_id, summary_json FROM garmin_activity_files WHERE athlete_id = ? "
            "AND status != 'done' ORDER BY start_utc",
            (athlete_id,),
        ).fetchall()
    done = []
    for row in rows:
        garmin_id = row["garmin_activity_id"]
        try:
            content, ext = _responses.extract_fit(run(athlete_id, lambda c, g=garmin_id: c.download_activity(g)))
        except Exception as exc:
            if _client.is_unauthorised(exc):
                raise
            _mark(athlete_id, garmin_id, "failed", None, _client.describe_error(exc))
            platform.log(athlete_id, "activities", "warning", f"Activity {garmin_id}: file not downloaded", "garmin")
            continue
        relative = f"fit/athlete_{athlete_id}/{garmin_id}.{ext}"
        target = platform.data_path() / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        _mark(athlete_id, garmin_id, "done", relative, None)
        done.append({"garmin_activity_id": garmin_id, "fit_path": relative, "summary": json.loads(row["summary_json"])})
    return done


def _mark(athlete_id: int, garmin_id: str, status: str, fit_path: str | None, error: str | None) -> None:
    with platform.connect() as conn:
        conn.execute(
            "UPDATE garmin_activity_files SET status = ?, fit_path = ?, last_error = ?, attempts = attempts + 1, "
            "fetched_utc = ? WHERE athlete_id = ? AND garmin_activity_id = ?",
            (status, fit_path, error, platform.utc_now(), athlete_id, garmin_id),
        )


# ---------- health ----------


def _store(conn, athlete_id: int, kind: str, day: str, status: str, data) -> None:
    conn.execute(
        "INSERT INTO garmin_health_raw (athlete_id, kind, calendar_date, status, data_json, attempts, fetched_utc) "
        "VALUES (?, ?, ?, ?, ?, 1, ?) ON CONFLICT (athlete_id, kind, calendar_date) DO UPDATE SET "
        "status = excluded.status, data_json = excluded.data_json, attempts = attempts + 1, "
        "fetched_utc = excluded.fetched_utc",
        (athlete_id, kind, day, status, json.dumps(data) if data is not None else None, platform.utc_now()),
    )


def fetch_health(athlete_id: int, kinds: tuple[str, ...], start: date, end: date) -> dict[str, dict[str, object]]:
    """Fetch each kind for each day from start to end (range calls in chunks of 30 days), store every response
    whole, and return {day: {kind: response}} for the days Garmin had data. A kind that fails is stored as
    failed for its days and the other kinds carry on."""
    out: dict[str, dict[str, object]] = {}
    days = [(start + timedelta(days=i)).isoformat() for i in range((end - start).days + 1)]
    for kind in kinds:
        by_day: dict[str, list] = {}
        failed = False
        chunk = start
        while chunk <= end:
            stop = min(end, chunk + timedelta(days=HISTORY_CHUNK_DAYS - 1))
            try:
                found = run(athlete_id, lambda c, s=chunk, e=stop, k=kind: RANGE_KINDS[k](c, s, e))
            except Exception as exc:
                if _client.is_unauthorised(exc):
                    raise
                failed = True
                platform.log(athlete_id, "health", "warning", f"Garmin {kind} not fetched: {exc}", "garmin")
                break
            for day, items in _responses.split_by_date(found).items():
                by_day.setdefault(day, []).extend(items)
            chunk = stop + timedelta(days=1)
        with platform.connect() as conn:
            for day in days:
                data = by_day.get(day)
                if failed and data is None:
                    _store(conn, athlete_id, kind, day, "failed", None)
                elif data and _responses.found(kind, data):
                    _store(conn, athlete_id, kind, day, "found", data)
                    out.setdefault(day, {})[kind] = data
                else:
                    _store(conn, athlete_id, kind, day, "empty", None)
    return out


def missing_days(athlete_id: int, kind: str, start: date, end: date) -> list[date]:
    """Days in the range with no data stored yet for a kind (not asked, empty or failed)."""
    with platform.connect() as conn:
        have = {
            r[0]
            for r in conn.execute(
                "SELECT calendar_date FROM garmin_health_raw WHERE athlete_id = ? AND kind = ? AND status = 'found' "
                "AND calendar_date BETWEEN ? AND ?",
                (athlete_id, kind, start.isoformat(), end.isoformat()),
            )
        }
    return [d for i in range((end - start).days + 1) if (d := start + timedelta(days=i)).isoformat() not in have]


def fetch_weigh_ins(athlete_id: int, start: date, end: date) -> list:
    """Garmin's weigh-in responses for the range, in 30-day calls (v1)."""
    out, chunk = [], start
    while chunk <= end:
        stop = min(end, chunk + timedelta(days=WEIGH_IN_RANGE_DAYS - 1))
        out.append(run(athlete_id, lambda c, s=chunk, e=stop: c.get_weight_measurements(s, e)))
        chunk = stop + timedelta(days=1)
    return out


def status(athlete_id: int, today: date) -> dict:
    """The key's state (v1 key_status) and the downloads that failed, for Settings > Garmin."""
    with platform.connect() as conn:
        link = conn.execute("SELECT * FROM garmin_links WHERE athlete_id = ?", (athlete_id,)).fetchone()
        failed = conn.execute(
            "SELECT garmin_activity_id, attempts, last_error FROM garmin_activity_files WHERE athlete_id = ? "
            "AND status = 'failed' ORDER BY start_utc",
            (athlete_id,),
        ).fetchall()
    out = {"failed_downloads": [dict(r) for r in failed], "last_ok_utc": None, "last_error": None}
    if link is None or not link["key_encrypted"]:
        return out | {"level": "missing", "text": "No Garmin key yet. Add one in Settings to start syncing."}
    out |= {"last_ok_utc": link["last_ok_utc"], "last_error": link["last_error"]}
    if not link["key_expires_date"]:
        return out | {"level": "ok", "text": "Garmin key saved. Expiry date not set."}
    expires = date.fromisoformat(link["key_expires_date"])
    days = (expires - today).days
    if days < 0:
        text = f"Garmin key expired on {expires:%d %b %Y}. Create a new one in Garmin Connect."
        return out | {"level": "error", "text": text}
    if days <= KEY_EXPIRY_WARNING_DAYS:
        text = f"Garmin key expires in {days} day{'s' if days != 1 else ''} ({expires:%d %b %Y})."
        return out | {"level": "warning", "text": text}
    return out | {"level": "ok", "text": f"Garmin key saved, valid until {expires:%d %b %Y}."}
