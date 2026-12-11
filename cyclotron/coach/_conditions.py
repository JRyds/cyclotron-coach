"""The conditions table under a full note: that morning's readings and the 7-day load against usual (v1
coach_package.conditions). Read from the package the note was written from, so it shows what the coach saw."""

CONDITION_READINGS = (
    ("rhr", "Resting HR", "resting_hr", "bpm"),
    ("hrv", "HRV overnight", "hrv_overnight_ms", "ms"),
    ("sleep_hours", "Sleep", "sleep_s", "h"),
)
WELL_ABOVE, WELL_BELOW = 1.5, 0.5  # D2 How you write: load well above at 1.5 times usual, well below under half


def _against(value, usual: dict | None) -> str | None:
    if not usual:
        return None
    if value < usual["usual_low"]:
        return "Lower"
    if value > usual["usual_high"]:
        return "Higher"
    return "Normal"


def load_against(load_7d, usual) -> str | None:
    if load_7d is None or not usual:
        return None
    if load_7d >= WELL_ABOVE * usual:
        return "Higher"
    return "Lower" if load_7d < WELL_BELOW * usual else "Normal"


def _plain(value) -> str:
    """56.0 as 56, 7.3 as 7.3."""
    return f"{value:g}" if isinstance(value, float) else str(value)


def table(package: dict) -> list[dict]:
    """Rows of name, value, usual and against; empty when the note had no conditions table."""
    if not (package.get("rules") or {}).get("conditions_table"):
        return []
    day = package["activity"]["date"]
    morning = next((d for d in package["morning"]["days"] if d["date"] == day), {})
    norms, rows = package["morning"].get("usual") or {}, []
    for key, name, column, unit in CONDITION_READINGS:
        value = morning.get(column)
        if value is None:
            continue
        value = round(value / 3600, 1) if key == "sleep_hours" else value
        usual = norms.get(key)
        rows.append({"name": name, "value": f"{value} {unit}", "against": _against(value, usual),
                     "usual": f"{_plain(usual['usual_low'])}-{_plain(usual['usual_high'])} {unit}" if usual else None})  # fmt: skip
    found = package.get("day") or {}
    if found.get("load_7d") is not None:
        usual_load = found.get("usual_load")
        rows.append({"name": "7-day load", "value": str(round(found["load_7d"])),
                     "usual": f"{round(usual_load)} (average week)" if usual_load is not None else None,
                     "against": load_against(found["load_7d"], usual_load)})  # fmt: skip
    return rows


# The columns each app-built table shows, with their headings (v1's efforts, laps and steps tables, in short).
COLUMNS = {
    "efforts": (("kind", "Effort"), ("distance_km", "At km"), ("duration_s", "Time"), ("avg_power_w", "Avg W"),
                ("np_w", "NP W"), ("pct_ftp", "% FTP"), ("avg_hr_bpm", "Avg HR"), ("avg_cadence_rpm", "Cadence"),
                ("grade_pct", "Grade %")),
    "laps": (("total_timer_time_s", "Time"), ("total_distance_m", "Distance km"), ("avg_power_w", "Avg W"),
             ("normalized_power_w", "NP W"), ("avg_heart_rate_bpm", "Avg HR"), ("avg_cadence_rpm", "Cadence")),
    "workout_steps": (("lap_no", "Lap"), ("step_index", "Step"), ("target", "Target"), ("target_low", "From"),
                      ("target_high", "To"), ("counted_s", "Time"), ("score_pct", "In target %")),
}  # fmt: skip
NUMBER_ROWS = ("laps",)  # tables whose rows get a number in front, as v1's laps table


def _clock(seconds) -> str:
    s = round(float(seconds))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _cell(key: str, value):
    """A table cell as shown: times as m:ss, distances in km, other numbers whole (grade and km to one place)."""
    if value is None or isinstance(value, str):
        return value
    if key.endswith("_s"):
        return _clock(value)
    if key == "total_distance_m":
        return f"{value / 1000:.2f}"
    if key in ("distance_km", "grade_pct"):
        return f"{value:.1f}"
    return round(value) if isinstance(value, float) else value


def placed(package: dict, note: dict) -> dict[str, dict]:
    """The app-built tables a note's sections place, from the package it was written from (the coach never writes a
    table's numbers): {name: {heads, rows}} with only the columns that hold something."""
    ride = package.get("ride") or {}
    found = {"efforts": (ride.get("cycling") or {}).get("efforts") or [], "laps": package.get("laps") or [],
             "workout_steps": (ride.get("execution") or {}).get("steps") or []}  # fmt: skip
    out = {}
    for name in {s.get("table") for s in note.get("sections", [])} & set(found):
        cols = [(k, head) for k, head in COLUMNS[name] if any(r.get(k) is not None for r in found[name])]
        rows = [[_cell(k, r.get(k)) for k, _ in cols] for r in found[name]]
        heads = [h for _, h in cols]
        if name in NUMBER_ROWS:
            heads, rows = ["Lap", *heads], [[n, *row] for n, row in enumerate(rows, start=1)]
        out[name] = {"heads": heads, "rows": rows}
    return out
