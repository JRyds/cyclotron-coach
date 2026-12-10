"""Dated values: FTP, max HR, weight, CP, W' and the 5-minute baseline (v1 athlete_profile.py and ftp.py).

Rules kept from v1:
- Never Garmin's settings or estimates. Values are entered, come from a confirmed test, an accepted
  suggestion, or (weight only) a Garmin weigh-in, which is a measurement.
- Every entry keeps the date it applies from. A second entry from the same source on the same day
  replaces that source's row, which stays in history (decision 0110).
- FTP and max HR before the first entry use the first entry (decision 0111). Weight is never filled in
  backwards (piece A rule 3).
- CP is never entered as FTP (D2 Part B 7).
"""

import json
from datetime import UTC, date, datetime

from cyclotron.platform import api as platform

KINDS = ("birth_date", "sex", "weight_kg", "max_hr")
SEXES = ("female", "male")  # for TRIMP's weighting only (decision 0109)
SOURCES = ("settings", "onboarding", "weigh_in", "ride", "suggestion")
SOURCE_NAMES = {"weigh_in": "weigh-in"}
FIGURE_KINDS = {"max_hr": "max_hr_bpm", "weight_kg": "weight_kg"}
TEST_FACTOR = 0.95

VALUE_KINDS = ("ftp", "max_hr", "weight", "cp", "w_prime", "p5_baseline")
VALUE_SOURCES = ("settings", "onboarding", "chat", "coach", "manual", "test", "ride", "suggestion", "weigh_in")
BACKFILLED = ("ftp", "max_hr")  # kinds whose first entry also applies before its date (decision 0111)


def add_value(
    athlete_id: int,
    kind: str,
    value: float,
    source: str,
    valid_from: date,
    *,
    method: str | None = None,
    measured_utc: str | None = None,
    activity_id: int | None = None,
    suggestion_id: int | None = None,
    detail: dict | None = None,
) -> int:
    if kind not in VALUE_KINDS or source not in VALUE_SOURCES:
        raise ValueError(f"{kind} / {source}")
    now = platform.utc_now()
    with platform.connect() as conn:
        if source != "weigh_in":  # every weigh-in is its own reading
            conn.execute(
                "UPDATE athletes_values SET replaced_utc = ? WHERE athlete_id = ? AND kind = ? AND valid_from_date = ? "
                "AND source = ? AND replaced_utc IS NULL",
                (now, athlete_id, kind, valid_from.isoformat(), source),
            )
        cursor = conn.execute(
            "INSERT INTO athletes_values (athlete_id, kind, value, valid_from_date, measured_utc, method, source, "
            "activity_id, suggestion_id, detail_json, entered_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                athlete_id,
                kind,
                float(value),
                valid_from.isoformat(),
                measured_utc,
                method,
                source,
                activity_id,
                suggestion_id,
                json.dumps(detail) if detail else None,
                now,
            ),
        )
    return cursor.lastrowid


def replace_test(athlete_id: int, activity_id: int) -> int:
    """Values a test ride set are no longer current (its label moved off). Kept in history."""
    with platform.connect() as conn:
        return conn.execute(
            "UPDATE athletes_values SET replaced_utc = ? WHERE athlete_id = ? AND activity_id = ? AND source = 'test' "
            "AND replaced_utc IS NULL",
            (platform.utc_now(), athlete_id, activity_id),
        ).rowcount


def history(athlete_id: int, kind: str) -> list[dict]:
    """Entries in force, oldest first: per day the newest current row (decision 0110)."""
    with platform.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM athletes_values WHERE athlete_id = ? AND kind = ? AND replaced_utc IS NULL "
            "ORDER BY valid_from_date, COALESCE(measured_utc, ''), entered_utc, id",
            (athlete_id, kind),
        ).fetchall()
    out = []
    for row in rows:
        entry = {
            "id": row["id"],
            "value": int(row["value"]) if kind in ("ftp", "max_hr", "cp", "p5_baseline") else row["value"],
            "valid_from": row["valid_from_date"],
            "measured_utc": row["measured_utc"],
            "method": row["method"],
            "source": row["source"],
            "activity_id": row["activity_id"],
            "detail": json.loads(row["detail_json"]) if row["detail_json"] else None,
        }
        if kind != "weight" and out and out[-1]["valid_from"] == entry["valid_from"]:
            out[-1] = entry
        else:
            out.append(entry)
    return out


def on(entries: list[dict], day: date | None, backfill: bool) -> dict | None:
    """The entry that applied on a day: the latest on or before it; before the first, the first entry
    when backfill is set (FTP, max HR), else None."""
    if not entries:
        return None
    if day is None:
        return entries[-1]
    found = None
    for entry in entries:
        if date.fromisoformat(entry["valid_from"]) <= day:
            found = entry
    return found if found is not None or not backfill else entries[0]


def values_on(athlete_id: int, day: date | None) -> dict:
    """Every value in force on a day: {kind: entry or None}."""
    return {kind: on(history(athlete_id, kind), day, kind in BACKFILLED) for kind in VALUE_KINDS}


def from_test(best_20min: int) -> int:
    """FTP from a 20-minute test: 95% of its average power (v1 ftp.from_test)."""
    return round(best_20min * TEST_FACTOR)


def critical_power(p5: int, p20: int) -> dict | None:
    """Two-point CP model from a 5-minute and a 20-minute effort (work = CP x t + W', annex C.9.4).
    Needs the 5-minute power above the 20-minute power."""
    if not p5 or not p20 or p5 <= p20:
        return None
    cp = (p20 * 1200 - p5 * 300) / (1200 - 300)
    w_prime = (p5 - cp) * 300
    return {"cp": round(cp), "w_prime_kj": round(w_prime / 1000, 1)}


# ---------- weigh-ins from Garmin (v1 athlete_profile.readings) ----------


def measured(value):
    """A body composition figure from the scale. 0 means the scale didn't measure it: stored blank (JP 26 Nov)."""
    return None if value in (None, 0) else value


def _kg(grams):
    return round(grams / 1000, 3) if isinstance(grams, (int, float)) else None


def _whole(value):
    return int(value) if isinstance(value, float) and value.is_integer() else value


def readings(response) -> list[dict]:
    """Every reading in Garmin's weigh-in response (dailyWeightSummaries, allWeightMetrics). Garmin sends grams."""
    out = []
    days = response.get("dailyWeightSummaries") if isinstance(response, dict) else None
    for day in days or []:
        for r in (day.get("allWeightMetrics") if isinstance(day, dict) else None) or []:
            stamp = r.get("timestampGMT")
            weight = _kg(r.get("weight"))
            if not weight or not isinstance(r.get("calendarDate"), str):
                continue
            out.append(
                {
                    "measured_date": r["calendarDate"][:10],
                    "measured_utc": platform.utc_text(datetime.fromtimestamp(stamp / 1000, UTC))
                    if isinstance(stamp, (int, float))
                    else None,
                    "weight_kg": weight,
                    "body_fat_pct": measured(r.get("bodyFat")),
                    "body_water_pct": measured(r.get("bodyWater")),
                    "muscle_mass_kg": _kg(measured(r.get("muscleMass"))),
                    "bone_mass_kg": _kg(measured(r.get("boneMass"))),
                    "visceral_fat_rating": _whole(measured(r.get("visceralFat"))),
                    "physique_rating": _whole(measured(r.get("physiqueRating"))),
                    "garmin_source": r.get("sourceType"),
                    "bmi": measured(r.get("bmi")),
                }
            )
    return out


def store_weigh_ins(athlete_id: int, response) -> int:
    """Save readings not stored yet as weight values. Returns how many were added."""
    known = {(e["valid_from"], e["measured_utc"], e["value"]) for e in history(athlete_id, "weight")}
    known_utc = {k[1] for k in known if k[1]}
    added = 0
    for r in readings(response):
        if (r["measured_utc"] and r["measured_utc"] in known_utc) or (
            not r["measured_utc"] and (r["measured_date"], None, r["weight_kg"]) in known
        ):
            continue
        detail = {k: v for k, v in r.items() if k not in ("measured_date", "measured_utc", "weight_kg")}
        add_value(
            athlete_id,
            "weight",
            r["weight_kg"],
            "weigh_in",
            date.fromisoformat(r["measured_date"]),
            measured_utc=r["measured_utc"],
            detail=detail,
        )
        added += 1
    return added
