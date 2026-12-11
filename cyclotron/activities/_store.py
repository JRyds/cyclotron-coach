"""Activity records, their FIT parts and 1-second streams (D3 sections 2 and 6).

One row per Garmin activity; its sessions keep their own parts and streams (a multisport file has several).
Sport comes from the FIT file, else from Garmin's type through v1's map (annex C.1.8, E.27). The local date
is the file's own (activity local_timestamp against timestamp, v1 ACT-005), else Garmin's local start time.
One bad file never stops the rest: the caller logs and carries on.
"""

import json
import zlib
from datetime import datetime
from pathlib import Path

from cyclotron.activities import _input
from cyclotron.fit import api as fit
from cyclotron.platform import api as platform

TYPE_SPORTS = {
    "indoor_cycling": ("cycling", "indoor_cycling"),
    "virtual_ride": ("cycling", "virtual_activity"),
    "road_biking": ("cycling", "road"),
    "cycling": ("cycling", None),
    "gravel_cycling": ("cycling", "gravel_cycling"),
    "mountain_biking": ("cycling", "mountain"),
    "walking": ("walking", None),
    "hiking": ("hiking", None),
    "running": ("running", None),
    "trail_running": ("running", "trail"),
    "treadmill_running": ("running", "treadmill"),
    "strength_training": ("training", "strength_training"),
    "lap_swimming": ("swimming", "lap_swimming"),
    "open_water_swimming": ("swimming", "open_water"),
}


def garmin_sport(type_key: str | None) -> tuple[str, str | None]:
    """The FIT sport and sub-sport for a Garmin activity type key (v1)."""
    if type_key in TYPE_SPORTS:
        return TYPE_SPORTS[type_key]
    if type_key and ("cycling" in type_key or "biking" in type_key):
        return "cycling", None
    return type_key or "generic", None


INDOOR_SUB_SPORTS = ("indoor_cycling", "virtual_activity")
STREAM_SKIP = ("fit_s", "timestamp_utc", "developer_fields")


def _local_start(parsed: fit.ParsedActivity, start_utc: str, summary: dict) -> str:
    activity = (parsed.file_parts.get("activity") or [{}])[0]
    if activity.get("timestamp_utc") and activity.get("local_timestamp_local"):
        utc = datetime.strptime(activity["timestamp_utc"], "%Y-%m-%dT%H:%M:%SZ")
        local = datetime.strptime(activity["local_timestamp_local"], "%Y-%m-%dT%H:%M:%S")
        start = datetime.strptime(start_utc, "%Y-%m-%dT%H:%M:%SZ")
        return (start + (local - utc)).strftime("%Y-%m-%dT%H:%M:%S")
    text = summary.get("startTimeLocal") or start_utc
    return datetime.fromisoformat(text[:19].replace(" ", "T")).strftime("%Y-%m-%dT%H:%M:%S")


def _stream(records: list[dict]) -> tuple[list[str], bytes]:
    columns = sorted({k for r in records for k, v in r.items() if k not in STREAM_SKIP and isinstance(v, int | float)})
    data = {c: [r.get(c) if isinstance(r.get(c), int | float) else None for r in records] for c in columns}
    return columns, zlib.compress(json.dumps(data, separators=(",", ":")).encode())


def _sum(sessions, key: str):
    values = [s.session.get(key) for s in sessions if s.session.get(key) is not None]
    return sum(values) if values else None


def add_from_fit(athlete_id: int, garmin_activity_id: str, fit_path: str, summary: dict) -> int | None:
    """Read a downloaded file and store the activity. Returns its id, or None for a file that isn't an activity
    or has no session. An activity already stored is read again in place (its input is kept)."""
    parsed = fit.read(platform.data_path() / fit_path)
    if not parsed.is_activity or not parsed.sessions:
        platform.log(athlete_id, "activities", "warning", f"Activity {garmin_activity_id}: no activity in the file",
                     "activities")  # fmt: skip
        return None
    first = parsed.sessions[0].session
    start_utc = first.get("start_time_utc") or summary.get("startTimeGMT", "").replace(" ", "T")[:19] + "Z"
    start_local = _local_start(parsed, start_utc, summary)
    if len(parsed.sessions) > 1:
        sport, sub_sport = "multisport", None
    else:
        sport = fit.type_name("sport", first.get("sport"))
        sub_sport = fit.type_name("sub_sport", first.get("sub_sport"))
        if sport is None:
            sport, sub_sport = garmin_sport(_type_key(summary))
    indoor = None if sport != "cycling" else int(sub_sport in INDOOR_SUB_SPORTS)
    workout = (parsed.file_parts.get("workout") or [{}])[0]
    row = {
        "athlete_id": athlete_id, "garmin_activity_id": garmin_activity_id, "fit_path": fit_path,
        "fit_reader_version": fit.READER_VERSION, "sport": sport, "sub_sport": sub_sport, "indoor": indoor,
        "name": summary.get("activityName"), "workout_name": workout.get("wkt_name"), "start_utc": start_utc,
        "start_local": start_local, "local_date": start_local[:10],
        "timer_s": _sum(parsed.sessions, "total_timer_time_s"), "elapsed_s": _sum(parsed.sessions, "total_elapsed_time_s"),
        "moving_s": summary.get("movingDuration"), "distance_m": _sum(parsed.sessions, "total_distance_m"),
        "ascent_m": _sum(parsed.sessions, "total_ascent_m"), "descent_m": _sum(parsed.sessions, "total_descent_m"),
        "food_kcal": summary.get("caloriesConsumed"), "drink_ml": summary.get("waterConsumed"),
        "sessions": len(parsed.sessions), "added_utc": platform.utc_now(),
    }  # fmt: skip
    with platform.connect() as conn:
        found = conn.execute(
            "SELECT id FROM activities_items WHERE athlete_id = ? AND garmin_activity_id = ?",
            (athlete_id, garmin_activity_id),
        ).fetchone()
        if found:
            activity_id = found[0]
            sets = ", ".join(f"{k} = ?" for k in row if k not in ("athlete_id", "garmin_activity_id", "added_utc"))
            values = [v for k, v in row.items() if k not in ("athlete_id", "garmin_activity_id", "added_utc")]
            conn.execute(f"UPDATE activities_items SET {sets} WHERE id = ?", (*values, activity_id))
            conn.execute("DELETE FROM activities_parts WHERE activity_id = ?", (activity_id,))
            conn.execute("DELETE FROM activities_streams WHERE activity_id = ?", (activity_id,))
        else:
            cols = ", ".join(row)
            activity_id = conn.execute(
                f"INSERT INTO activities_items ({cols}) VALUES ({', '.join('?' * len(row))})", tuple(row.values())
            ).lastrowid
        for s in parsed.sessions:
            _store_session(conn, athlete_id, activity_id, parsed, s)
    rpe, feel = first.get("workout_rpe"), first.get("workout_feel")
    _input.set_device_effort(athlete_id, activity_id, round(rpe / 10) if rpe else None, feel)
    return activity_id


def _type_key(summary: dict) -> str | None:
    value = summary.get("activityType")
    return value.get("typeKey") if isinstance(value, dict) else value if isinstance(value, str) else None


def _store_session(conn, athlete_id: int, activity_id: int, parsed: fit.ParsedActivity, s: fit.Session) -> None:
    def js(value) -> str:
        return json.dumps(value, default=str)

    steps = parsed.file_parts.get("workout_step", [])
    conn.execute(
        "INSERT INTO activities_parts (activity_id, athlete_id, session_no, sport, sub_sport, session_json, "
        "laps_json, events_json, workout_steps_json, climbpro_json, device_json, zones_target_json, "
        "time_in_zone_json, sets_json, has_workout, decode_notes_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            activity_id, athlete_id, s.no, fit.type_name("sport", s.session.get("sport")),
            fit.type_name("sub_sport", s.session.get("sub_sport")), js(s.session), js(s.parts.get("lap", [])),
            js(s.parts.get("event", [])), js(steps), js(s.parts.get("climb_pro", [])),
            js(parsed.file_parts.get("device_info", [])), js(parsed.file_parts.get("zones_target", [])),
            js(s.parts.get("time_in_zone", [])), js(s.parts.get("set", [])), int(bool(steps)),
            js(parsed.notes + ([("session_built", "")] if parsed.session_built else [])),
        ),
    )  # fmt: skip
    columns, data = _stream(s.records)
    conn.execute(
        "INSERT INTO activities_streams (activity_id, athlete_id, session_no, columns_json, data) VALUES (?, ?, ?, ?, ?)",
        (activity_id, athlete_id, s.no, json.dumps(columns), data),
    )


ITEM_COLUMNS = (
    "id, athlete_id, garmin_activity_id, sport, sub_sport, indoor, name, workout_name, start_utc, start_local, "
    "local_date, timer_s, elapsed_s, moving_s, distance_m, ascent_m, descent_m, food_kcal, drink_ml, sessions, hidden"
)


GARMIN_KJ_PER_KCAL = 4.19  # v1 garmin_figures.py: Garmin's own factor for food eaten


def food_kj(food_kcal: float | None) -> float | None:
    """Food eaten in kJ, as v1 showed it."""
    return None if food_kcal is None else food_kcal * GARMIN_KJ_PER_KCAL


def list_items(athlete_id: int, start: str | None = None, end: str | None = None, hidden: bool = False) -> list[dict]:
    where, args = ["athlete_id = ?"], [athlete_id]
    if start:
        where.append("local_date >= ?")
        args.append(start)
    if end:
        where.append("local_date <= ?")
        args.append(end)
    if not hidden:
        where.append("hidden = 0")
    # The first session's average HR and work time ride along for the list's figures (v1 Activities list).
    extra = ("json_extract(p.session_json, '$.avg_heart_rate_bpm') AS avg_hr, "
             "json_extract(p.session_json, '$.active_time_s') AS work_s")  # fmt: skip
    columns = ", ".join(f"i.{c.strip()}" for c in ITEM_COLUMNS.split(","))
    with platform.connect() as conn:
        rows = conn.execute(
            f"SELECT {columns}, {extra} FROM activities_items i LEFT JOIN activities_parts p "
            f"ON p.activity_id = i.id AND p.session_no = 0 WHERE {' AND '.join('i.' + w for w in where)} "
            "ORDER BY i.start_utc DESC",
            args,
        ).fetchall()
    return [dict(r) for r in rows]


def get(athlete_id: int, activity_id: int) -> dict | None:
    with platform.connect() as conn:
        row = conn.execute(
            f"SELECT {ITEM_COLUMNS} FROM activities_items WHERE id = ? AND athlete_id = ?", (activity_id, athlete_id)
        ).fetchone()
        if row is None:
            return None
        parts = conn.execute(
            "SELECT * FROM activities_parts WHERE activity_id = ? ORDER BY session_no", (activity_id,)
        ).fetchall()
    out = dict(row)
    out["parts"] = [
        {k: (json.loads(p[k]) if k.endswith("_json") else p[k]) for k in p.keys() if k not in ("athlete_id",)}
        for p in parts
    ]
    out["input"] = _input.get(athlete_id, activity_id)
    return out


def streams(athlete_id: int, activity_id: int, session_no: int = 0) -> dict[str, list]:
    """The session's 1-second records as columns (v1's column names, plus `utc`)."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT data FROM activities_streams WHERE activity_id = ? AND athlete_id = ? AND session_no = ?",
            (activity_id, athlete_id, session_no),
        ).fetchone()
    return json.loads(zlib.decompress(row["data"])) if row else {}


def hide(athlete_id: int, activity_id: int, hidden: bool = True) -> None:
    with platform.connect() as conn:
        conn.execute(
            "UPDATE activities_items SET hidden = ? WHERE id = ? AND athlete_id = ?",
            (int(hidden), activity_id, athlete_id),
        )


def fit_file(athlete_id: int, activity_id: int) -> Path | None:
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT fit_path FROM activities_items WHERE id = ? AND athlete_id = ?", (activity_id, athlete_id)
        ).fetchone()
    return platform.data_path() / row[0] if row else None
