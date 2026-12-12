"""Reading FIT files with Garmin's own FIT SDK (v1 fit_reader.py, annex C.1 and E.2).

Gives plain Python data: every message type the file holds, each message as Garmin's SDK decoded it, and
the session each one belongs to. No web or database code here.

Decoder options are Garmin's defaults (scale and offset applied, sub-fields and components expanded, heart
rate messages merged into records), except two conversions that _names.py does itself from the
profile: enum codes stay numbers (some real codes have no public name, and the SDK would turn some bit-field
values into flag names) and times stay FIT seconds (stored as ISO 8601 text).
"""

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from importlib.metadata import version
from pathlib import Path
from typing import Any

from garmin_fit_sdk import Decoder, Profile, Stream

from cyclotron.fit import _names

ACTIVITY_FILE = 4  # file_id.type for an activity file (Garmin's file type list)

# Profile messages_key (e.g. "record_mesgs") -> message name, for every documented message.
_KEY_TO_NAME = {m["messages_key"]: m["name"] for m in Profile["messages"].values()}
_FIT_EPOCH = datetime(1989, 12, 31, tzinfo=UTC)


def sdk_version() -> str:
    """The installed Garmin FIT SDK version."""
    return version("garmin-fit-sdk")


@dataclass
class FitRead:
    """A decoded file. `messages` holds every documented message type the file has, in file order, each
    message as a dict with v1's column names; `session_of` gives, for each message, the index of the
    session it belongs to (None when it has no time or falls outside every session)."""

    messages: dict[str, list[dict]] = field(default_factory=dict)
    session_of: dict[str, list[int | None]] = field(default_factory=dict)
    file_id: dict = field(default_factory=dict)
    developer_apps: list[dict] = field(default_factory=list)
    developer_fields: list[dict] = field(default_factory=list)
    notes: list[tuple[str, str]] = field(default_factory=list)
    undocumented_messages: int = 0
    unnamed_fields: int = 0
    session_built: bool = False
    is_activity: bool = True
    sdk: str = field(default_factory=sdk_version)


def _whole(value: Any) -> int | None:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None


def value_for(kind: str, value: Any, notes: list, where: str) -> Any:
    """A value from Garmin's SDK as v1 stored it. None (with a note) for a value that doesn't fit, so one odd
    value never stops the file being read (v1 fit_store.value_for)."""
    if value is None:
        return None
    if kind == "time_utc":
        seconds = _whole(value)
        if seconds is None or seconds < _names.RELATIVE_TIME_BELOW:
            notes.append(("relative_time", where))
            return None
        return (_FIT_EPOCH + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if kind == "time_local":
        return (_FIT_EPOCH.replace(tzinfo=None) + timedelta(seconds=int(value))).strftime("%Y-%m-%dT%H:%M:%S")
    if kind == "text":
        if isinstance(value, list):  # FIT strings end at the first null; the SDK gives the padding as a list
            value = value[0] if value else None
        return None if value in (None, "") else str(value)
    if kind == "blob":
        parts = value if isinstance(value, list) else [value]
        return bytes(p for p in parts if p is not None).hex()
    if isinstance(value, list):
        return [value_for(kind, v, notes, where) for v in value]
    if kind == "real":
        return float(value)
    if kind == "raw" and isinstance(value, float):
        return value
    number = _whole(value)
    if number is None or (kind == "bool" and number not in (0, 1)):
        notes.append(("unexpected_value", where))
        return None
    return number


def _convert(name: str, message: dict, notes: list) -> dict:
    """One message with v1's column names. The raw FIT timestamp is kept as `fit_s` for ordering."""
    columns = _names.fields(name)
    out: dict[str, Any] = {}
    for key, value in message.items():
        if not isinstance(key, str) or key == "developer_fields":
            continue
        column, kind, array = columns.get(key, (key, "raw", False))
        if isinstance(value, list) and not array and kind not in ("text", "blob", "raw"):
            notes.append(("unexpected_array", f"{name}.{key}"))
            continue
        out[column] = value_for(kind, value, notes, f"{name}.{key}")
    when = _when(message)
    if when is not None:
        out["fit_s"] = when
    if message.get("developer_fields"):
        out["developer_fields"] = dict(message["developer_fields"])
    return out


def read(path: str | Path) -> FitRead:
    """Decode a FIT file into its messages, developer fields and decode errors."""
    decoder = Decoder(Stream.from_file(str(path)))
    raw, errors = decoder.read(convert_types_to_strings=False, convert_datetimes_to_dates=False)
    out = FitRead()
    for error in errors:  # Garmin's advice: keep what decoded before the error
        out.notes.append(("decode_error", f"{type(error).__name__}: {error}"))

    file_ids = raw.get("file_id_mesgs", [])
    out.file_id = _convert("file_id", file_ids[0], out.notes) if file_ids else {}
    if len(file_ids) > 1:
        out.notes.append(("extra_file_id", f"{len(file_ids)} file_id messages; the first is used"))
    if out.file_id.get("type") != ACTIVITY_FILE:
        out.is_activity = False
        out.notes.append(("not_activity", f"file type {out.file_id.get('type')!r}, not an activity file (4)"))
        return out

    raw_messages: dict[str, list[dict]] = {}
    for key, mesgs in raw.items():
        name = _KEY_TO_NAME.get(key)
        if name is None:
            out.undocumented_messages += len(mesgs)
            continue
        out.unnamed_fields += sum(1 for m in mesgs for f in m if not isinstance(f, str))
        if name not in _names.HANDLED_ELSEWHERE:
            raw_messages[name] = mesgs
    _developer(raw, out)
    if not raw_messages.get("session"):
        _build_session(raw_messages, out)
    _assign_sessions(raw_messages, out)
    out.messages = {name: [_convert(name, m, out.notes) for m in mesgs] for name, mesgs in raw_messages.items()}
    return out


def _developer(raw: dict, out: FitRead) -> None:
    """Connect IQ apps and their field definitions (Garmin's developer data cookbook)."""
    for m in raw.get("developer_data_id_mesgs", []):
        if m.get("developer_data_index") is None:
            continue
        out.developer_apps.append(
            {
                "developer_index": m["developer_data_index"],
                "application_id_hex": _hex(m.get("application_id")),
                "developer_id_hex": _hex(m.get("developer_id")),
                "manufacturer_id": m.get("manufacturer_id"),
                "application_version": m.get("application_version"),
            }
        )
    for key, m in enumerate(raw.get("field_description_mesgs", [])):
        if m.get("developer_data_index") is None or m.get("field_definition_number") is None:
            continue
        out.developer_fields.append(
            {
                "key": key,  # how Garmin's SDK names this field in a message's developer_fields
                "developer_index": m["developer_data_index"],
                "field_number": m["field_definition_number"],
                "field_name": m.get("field_name"),
                "units": m.get("units"),
                "base_type": m.get("fit_base_type_id"),
                "scale": m.get("scale"),
                "offset": m.get("offset"),
                "native_message": m.get("native_mesg_num"),
                "native_field": m.get("native_field_num"),
            }
        )


def _hex(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, int):
        value = [value]
    return bytes(v for v in value if v is not None).hex()


def _build_session(messages: dict[str, list[dict]], out: FitRead) -> None:
    """A file with records but no session (a recording cut short): build one from the first and last record
    times, as Garmin advises. Only what the records say is filled in; marked as built by the app."""
    stamps = [r["timestamp"] for r in messages.get("record", []) if isinstance(r.get("timestamp"), int)]
    if not stamps:
        return
    sport = (messages.get("sport") or [{}])[0]
    messages["session"] = [
        {
            "start_time": min(stamps),
            "timestamp": max(stamps),
            "total_elapsed_time": float(max(stamps) - min(stamps)),
            "sport": sport.get("sport"),
            "sub_sport": sport.get("sub_sport"),
        }
    ]
    out.session_built = True


def _when(m: dict) -> int | None:
    for key in ("timestamp", "start_time"):
        value = m.get(key)
        if isinstance(value, int):
            return value
    return None


def _assign_sessions(messages: dict[str, list[dict]], out: FitRead) -> None:
    """Which session each message belongs to (Garmin's cookbook: by the session's time span; laps by
    first_lap_index and num_laps when the session has them)."""
    sessions = messages.get("session", [])
    spans = []
    for s in sessions:
        start = s.get("start_time")
        end = s.get("timestamp")
        # The session's span is start_time to start_time + total_elapsed_time. Its timestamp is normally the end,
        # but some devices write the start there (JP's Edge and Epix files do), so the later of the two is used.
        elapsed = s.get("total_elapsed_time")
        if isinstance(start, int) and isinstance(elapsed, (int, float)):
            by_elapsed = start + math.ceil(elapsed)
            end = max(end, by_elapsed) if isinstance(end, int) else by_elapsed
        spans.append((start, end) if isinstance(start, int) and isinstance(end, int) else None)

    def by_time(m: dict) -> int | None:
        moment = _when(m)
        if moment is None:
            return None
        for i, span in enumerate(spans):
            if span and span[0] <= moment <= span[1]:
                return i
        return None

    lap_owner: dict[int, int] = {}
    for i, s in enumerate(sessions):
        first, count = s.get("first_lap_index"), s.get("num_laps")
        if isinstance(first, int) and isinstance(count, int):
            for lap in range(first, first + count):
                lap_owner.setdefault(lap, i)

    for name, mesgs in messages.items():
        if name in _names.FILE_LEVEL:
            continue
        if name == "lap":
            out.session_of[name] = [lap_owner[i] if i in lap_owner else by_time(m) for i, m in enumerate(mesgs)]
        else:
            out.session_of[name] = [by_time(m) for m in mesgs]
