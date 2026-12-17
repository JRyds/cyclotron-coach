"""Stored bundles and the look-up rows kept from them: best efforts, steady blocks, HR minutes, CP from rides."""

import json
from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.platform import api as platform
from cyclotron.science import api as science

CP_POINTS_S = (180, 420, 720)  # D2 section 7: best 3, 7 and 12 minutes
CP_FROM_RIDES_DAYS = 90  # D2 section 7 Choice


def _js(value) -> str:
    return json.dumps(value, default=str, separators=(",", ":"))


def save(athlete_id: int, activity_id: int, local_date: str, version: int, used: dict, settings: dict, bundle: dict,
         waiting: dict) -> None:  # fmt: skip
    no, cycling = bundle["session_no"], bundle.get("cycling") or {}
    key = (activity_id, no)
    with platform.connect() as conn:
        for table in ("analysis_best_efforts", "analysis_steady_blocks", "analysis_hr_minutes"):
            conn.execute(f"DELETE FROM {table} WHERE activity_id = ? AND session_no = ?", key)
        conn.execute(
            "INSERT INTO analysis_bundles (activity_id, athlete_id, session_no, local_date, processing_version, "
            "values_used_json, settings_used_json, bundle_json, waiting_json, error, computed_utc) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?) ON CONFLICT (activity_id, session_no) DO UPDATE SET "
            "local_date = excluded.local_date, processing_version = excluded.processing_version, "
            "values_used_json = excluded.values_used_json, settings_used_json = excluded.settings_used_json, "
            "bundle_json = excluded.bundle_json, waiting_json = excluded.waiting_json, error = NULL, "
            "computed_utc = excluded.computed_utc",
            (activity_id, athlete_id, no, local_date, version, _js(used), _js(settings), _js(bundle), _js(waiting),
             platform.utc_now()),
        )  # fmt: skip
        conn.executemany(
            "INSERT INTO analysis_best_efforts (activity_id, athlete_id, session_no, local_date, duration_s, start_s, "
            "watts, after_kj_per_kg, kj_per_kg_above_cp, weight_kg) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(activity_id, athlete_id, no, local_date, b["duration_s"], b["start_s"], b["watts"],
              b["kj_per_kg_before"], b["above_cp_kj_per_kg_before"], cycling.get("weight_used_kg"))
             for b in cycling.get("best_power", [])],
        )  # fmt: skip
        conn.executemany(
            "INSERT INTO analysis_steady_blocks (activity_id, athlete_id, session_no, local_date, band, start_s, "
            "duration_s, avg_power, avg_hr, ef, decoupling_pct, temperature_c) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [(activity_id, athlete_id, no, local_date, b["level"], b["start_s"], b["duration_s"], b.get("avg_power_w"),
              b.get("avg_hr_bpm"), b.get("ef"), b.get("decoupling_pct"), b.get("temperature_c"))
             for b in cycling.get("steady_blocks", [])],
        )  # fmt: skip
        conn.executemany(
            "INSERT INTO analysis_hr_minutes VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(activity_id, athlete_id, no, local_date, m, h, w) for m, (h, w) in cycling.get("hr_minutes", [])],
        )


def save_error(athlete_id: int, activity_id: int, local_date: str, version: int, error: str) -> None:
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO analysis_bundles (activity_id, athlete_id, session_no, local_date, processing_version, "
            "values_used_json, settings_used_json, bundle_json, waiting_json, error, computed_utc) "
            "VALUES (?, ?, 0, ?, ?, '{}', '{}', '{}', '{}', ?, ?) ON CONFLICT (activity_id, session_no) DO UPDATE "
            "SET processing_version = excluded.processing_version, error = excluded.error, "
            "computed_utc = excluded.computed_utc",
            (activity_id, athlete_id, local_date, version, error, platform.utc_now()),
        )


def bundles(athlete_id: int, activity_id: int) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM analysis_bundles WHERE activity_id = ? AND athlete_id = ? ORDER BY session_no",
            (activity_id, athlete_id),
        ).fetchall()
    return [{**json.loads(r["bundle_json"]), "values_used": json.loads(r["values_used_json"]),
             "settings_used": json.loads(r["settings_used_json"]), "waiting": json.loads(r["waiting_json"]),
             "error": r["error"], "processing_version": r["processing_version"]} for r in rows]  # fmt: skip


def locked_resting_hr(athlete_id: int, activity_id: int) -> float | None:
    """The resting HR TRIMP already used: once computed it never moves (Part B 2)."""
    with platform.connect() as conn:
        row = conn.execute(
            "SELECT json_extract(bundle_json, '$.hr.resting_hr_used_bpm') FROM analysis_bundles "
            "WHERE activity_id = ? AND athlete_id = ? AND session_no = 0",
            (activity_id, athlete_id),
        ).fetchone()
    return row[0] if row else None


def best_efforts(athlete_id: int, duration_s: int, start: date, end: date) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM analysis_best_efforts WHERE athlete_id = ? AND duration_s = ? AND local_date BETWEEN ? "
            "AND ? ORDER BY watts DESC, local_date",
            (athlete_id, duration_s, start.isoformat(), end.isoformat()),
        ).fetchall()
    return [dict(r) for r in rows]


def cp_from_rides(athlete_id: int, as_of: date) -> dict | None:
    """CP and W' fitted on the best 3, 7 and 12 minutes of the 90 days up to the day before `as_of`; kept per day."""
    start, end = as_of - timedelta(days=CP_FROM_RIDES_DAYS), as_of - timedelta(days=1)
    hidden_ids = {
        a["id"]
        for a in activities.list(athlete_id, start=start.isoformat(), end=end.isoformat(), hidden=True)
        if a.get("hidden")
    }
    points = []
    for seconds in CP_POINTS_S:
        found = [r for r in best_efforts(athlete_id, seconds, start, end) if r["activity_id"] not in hidden_ids]
        if found:
            points.append({"duration_s": seconds, "watts": found[0]["watts"], "date": found[0]["local_date"]})
    fitted = science.fit_cp([(p["duration_s"], p["watts"]) for p in points]) if len(points) == 3 else None
    if fitted is None:
        return None
    with platform.connect() as conn:
        conn.execute(
            "INSERT INTO analysis_cp_from_rides VALUES (?, ?, ?, ?, ?) ON CONFLICT (athlete_id, as_of_date) "
            "DO UPDATE SET cp = excluded.cp, w_prime = excluded.w_prime, points_json = excluded.points_json",
            (athlete_id, as_of.isoformat(), fitted["cp"], fitted["w_prime_kj"], _js(points)),
        )
    return {**fitted, "points": points}


def hr_minutes(athlete_id: int, start: date, end: date) -> list[dict]:
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM analysis_hr_minutes WHERE athlete_id = ? AND local_date BETWEEN ? AND ? "
            "ORDER BY local_date, activity_id, minute",
            (athlete_id, start.isoformat(), end.isoformat()),
        ).fetchall()
    return [dict(r) for r in rows]


def activity_ids_from(athlete_id: int, day: date | None, version: int) -> list[int]:
    """Activities to work out: from a day on, or any never worked out or on an older version."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT activity_id FROM analysis_bundles WHERE athlete_id = ? AND (local_date >= ? OR "
            "processing_version < ?)",
            (athlete_id, day.isoformat() if day else "9999", version),
        ).fetchall()
    return [r[0] for r in rows]


def waiting_ids(athlete_id: int) -> list[tuple[int, str]]:
    """(activity_id, local_date) of activities with a figure still waiting for its readings."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT activity_id, local_date FROM analysis_bundles WHERE athlete_id = ? AND waiting_json != '{}' "
            "AND error IS NULL ORDER BY local_date",
            (athlete_id,),
        ).fetchall()
    return [(r[0], r[1]) for r in rows]
