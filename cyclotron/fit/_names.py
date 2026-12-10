"""How a FIT field is named and typed in the plain data `fit.read()` gives (v1 fit_schema.py, kept for names).

v1 stored every message in generated tables; v2 keeps only the parts the figures and coach use (JP, 10 Dec),
but every message keeps v1's column names so the carried calculation rules read the same fields:
- column name = Garmin's field name plus a unit suffix (`avg_heart_rate_bpm`); times end `_utc` or `_local`
- enum codes stay numbers; times become ISO text; a date_time below FIT's minimum is relative and left blank
"""

from functools import cache

from garmin_fit_sdk import Profile

HANDLED_ELSEWHERE = ("file_id", "developer_data_id", "field_description", "hr")

# Messages that belong to the whole file, not to a session: no session_no column.
FILE_LEVEL = ("activity", "session")

# Types in Garmin's profile that are numbers with flag bits or special markers, not lists of names.
# Stored as the raw number. Every profile type used by a stored field with a non-enum base type must be
# listed here or be a real enum (test_fit_schema checks it), so a new SDK forces a decision.
BIT_FIELD_TYPES = frozenset(
    {
        "message_index",  # bit 15 = selected, bits 0-11 = index
        "left_right_balance",  # bit 7 = right, bits 0-6 = percent
        "left_right_balance_100",  # bit 15 = right, bits 0-13 = percent * 100
        "activity_class",  # bit 7 = athlete, bits 0-6 = level
        "device_index",  # 0 = creator, other numbers are sensors
        "user_local_id",  # ranges, not names
        "workout_capabilities",  # flags
        "auto_activity_detect",  # flags
        "localtime_into_day",  # seconds
        "workout_hr",  # 0-100 = % of max HR, above 100 = bpm + 100
        "workout_power",  # 0-1000 = % of FTP, above 1000 = watts + 1000
    }
)

# Profile types with a non-enum base type that are true lists of names (codes stored, names looked up).
NUMERIC_BASED_ENUMS = frozenset(
    {"battery_status", "exercise_category", "fit_base_type", "fit_base_unit", "manufacturer", "mesg_num", "set_type"}
)

TIME_UTC = "date_time"
TIME_LOCAL = "local_date_time"
FIT_EPOCH_S = 631065600  # 1989-12-31T00:00:00Z as a Unix time
RELATIVE_TIME_BELOW = 0x10000000  # FIT: a date_time below this is seconds since device power-up

# Garmin's unit → column suffix. None: no suffix (no unit, or one that depends on the sport or sensor).
UNIT_SUFFIX = {
    "": None,
    "%": "_pct",
    "percent": "_pct",
    "% or bpm": None,
    "% or watts": None,
    "depends on sensor": None,
    "Breaths/min": "_brpm",
    "C": "_c",
    "Flow": "_flow",
    "J": "_j",
    "L/min": "_l_per_min",
    "OTUs": "_otus",
    "Pa": "_pa",
    "V": "_v",
    "bar/min": "_bar_per_min",
    "bpm": "_bpm",
    "calories": "_kcal",  # FIT's calories are kilocalories
    "counts": "_counts",
    "cycles": "_cycles",
    "degrees": "_deg",
    "g/dL": "_g_per_dl",
    "hr": "_h",
    "if": None,  # intensity factor: no unit
    "J/kg": "_j_per_kg",
    "kGrit": "_kgrit",
    "kcal": "_kcal",
    "kg": "_kg",
    "km": "_km",
    "lengths": "_lengths",
    "m": "_m",
    "m/s": "_mps",
    "mS": "_millisiemens",
    "min": "_min",
    "minutes": "_min",
    "mm": "_mm",
    "ms": "_ms",
    "pushes": "_pushes",
    "pushes/min": "_pushes_per_min",
    "reps": "_reps",
    "rpm": "_rpm",
    "s": "_s",
    "semicircles": "_semicircles",
    "steps": "_steps",
    "strides": "_strides",
    "strides/min": "_strides_per_min",
    "strokes": "_strokes",
    "strokes / length": "_strokes_per_length",
    "strokes/length": "_strokes_per_length",
    "strokes/lap": "_strokes_per_lap",
    "strokes/min": "_strokes_per_min",
    "swim_stroke": None,  # Garmin's profile names the type as the unit here
    "tss": None,  # training stress score: no unit
    "watts": "_w",
    "years": "_years",
}

SEMICIRCLE_TO_DEG = "180.0 / 2147483648.0"


def _units(raw) -> str:
    """A profile unit as one string. A list (fields with components) counts only when all parts agree."""
    if isinstance(raw, list):
        parts = {u for u in raw if u}
        return parts.pop() if len(parts) == 1 else ""
    return raw or ""


def suffix(units) -> str:
    """The column-name suffix for a Garmin unit; raises for a unit with no suffix."""
    unit = _units(units)
    if unit not in UNIT_SUFFIX:
        raise ValueError(f"Garmin unit {unit!r} has no column suffix in app/fit_schema.UNIT_SUFFIX")
    return UNIT_SUFFIX[unit] or ""


def kind_of(fit_type: str, base_type: str, scale: list, units) -> str:
    """How a field is stored: time_utc, time_local, enum, bool, text, blob, raw (bit field or a field with
    several scales, stored as the file holds it), int or real."""
    if fit_type == TIME_UTC:
        return "time_utc"
    if fit_type == TIME_LOCAL:
        return "time_local"
    if fit_type == "bool":
        return "bool"
    if base_type == "string":
        return "text"
    if base_type == "byte":
        return "blob"
    if fit_type in BIT_FIELD_TYPES:
        return "raw"
    if fit_type in Profile["types"]:
        if base_type != "enum" and fit_type not in NUMERIC_BASED_ENUMS:
            raise ValueError(f"FIT type {fit_type!r} ({base_type}) is neither a listed bit field nor a listed enum")
        return "enum"
    if len(scale) > 1:
        return "raw"
    if base_type in ("float32", "float64") or (scale and scale[0] != 1):
        return "real"
    return "int"


def column_name(name: str, kind: str, units) -> str:
    """A FIT field's column name: time columns end _utc or _local, others carry their unit suffix."""
    if kind == "time_utc":
        return f"{name}_utc"
    if kind == "time_local":
        return f"{name}_local"
    if kind in ("int", "real"):
        end = suffix(units)
        return name if not end or name.endswith(end) else name + end
    return name


# Notes the reader can record against a file.
NOTE_KINDS = (
    "decode_error",  # Garmin's SDK stopped with an error; what came before it is stored
    "not_activity",  # file_id says the file isn't an activity file; nothing else is stored
    "not_stored_message",  # a documented message with no table yet (a migration adds one)
    "extra_file_id",  # more than one file_id message; the first is used
    "relative_time",  # a date_time below FIT's minimum: seconds since power-up, not a date; left blank
    "unexpected_array",  # several values for a field the profile defines as single; left blank
    "unexpected_value",  # a value the column can't hold (e.g. bool not 0 or 1); left blank
)


@cache
def fields(message: str) -> dict[str, tuple[str, str, bool]]:
    """For one message: Garmin field name -> (column name, kind, is_array), sub-fields included."""
    found = {m["name"]: m for m in Profile["messages"].values()}.get(message)
    if found is None:
        return {}
    out: dict[str, tuple[str, str, bool]] = {}
    for f in found["fields"].values():
        try:
            kind = kind_of(f["type"], f["base_type"], f["scale"], f["units"])
            column = column_name(f["name"], kind, f["units"])
        except ValueError:
            kind, column = "raw", f["name"]
        array = f["array"] == "true" and f["base_type"] not in ("string", "byte")
        unit_differs = False
        for s in f["sub_fields"]:
            if s["has_components"] or array or s["name"] in out:
                continue
            is_enum = s["type"] in Profile["types"] and s["type"] not in (*BIT_FIELD_TYPES, TIME_UTC, TIME_LOCAL)
            try:
                sub_kind = kind_of(s["type"], "enum" if is_enum else f["base_type"], s["scale"], s["units"])
                out[s["name"]] = (column_name(s["name"], sub_kind, s["units"]), sub_kind, False)
                if sub_kind in ("int", "real") and suffix(s["units"]) != suffix(f["units"]):
                    unit_differs = True
            except ValueError:
                out[s["name"]] = (s["name"], "raw", False)
        # When the unit depends on the sport (cadence: rpm, strides or strokes a minute), the column has no
        # unit suffix; the sub-fields carry it (v1 fit_schema.messages).
        out[f["name"]] = (f["name"] if unit_differs and kind in ("int", "real") else column, kind, array)
    return out


def type_name(fit_type: str, code: int | None) -> str | None:
    """Garmin's name for an enum code (sport 2 -> "cycling"), or None when the profile has none."""
    if code is None:
        return None
    return Profile["types"].get(fit_type, {}).get(code)
