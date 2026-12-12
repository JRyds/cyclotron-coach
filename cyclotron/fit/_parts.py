"""The parts of a decoded file the app keeps (JP, 10 Dec): per session its session message, laps, events,
workout steps, ClimbPro, zones, time in zone, sets and lengths, and the 1-second records; per file the
device list, file id and notes. Everything else in the file is left on disk in the original .fit."""

from dataclasses import dataclass, field

from cyclotron.fit._names import FIT_EPOCH_S
from cyclotron.fit._read import FitRead

SESSION_PARTS = ("lap", "event", "record", "climb_pro", "time_in_zone", "set", "length", "split", "hrv")
FILE_PARTS = ("device_info", "workout", "workout_step", "zones_target", "user_profile", "activity", "sport")


@dataclass
class Session:
    """One session: its session message and its own messages, each list in file order. Records carry `utc`
    (seconds since 1970) for the timeline."""

    no: int
    session: dict
    parts: dict[str, list[dict]] = field(default_factory=dict)

    @property
    def records(self) -> list[dict]:
        return self.parts.get("record", [])

    def timer_events(self) -> list[tuple[int, int]]:
        """(utc seconds, event_type) for the session's timer events (v1 timeline input)."""
        return [
            (e["fit_s"] + FIT_EPOCH_S, e["event_type"])
            for e in self.parts.get("event", [])
            if e.get("event") == 0 and isinstance(e.get("fit_s"), int) and e.get("event_type") is not None
        ]


@dataclass
class ParsedActivity:
    is_activity: bool
    file_id: dict
    sessions: list[Session]
    file_parts: dict[str, list[dict]]
    notes: list[tuple[str, str]]
    developer_fields: list[dict]
    session_built: bool
    sdk: str


def parts(fit: FitRead) -> ParsedActivity:
    sessions = [Session(no, s) for no, s in enumerate(fit.messages.get("session", []))]
    for name in SESSION_PARTS:
        owners = fit.session_of.get(name, [])
        for message, owner in zip(fit.messages.get(name, []), owners, strict=False):
            if owner is None:
                continue
            if "fit_s" in message:
                message["utc"] = message["fit_s"] + FIT_EPOCH_S
            sessions[owner].parts.setdefault(name, []).append(message)
    return ParsedActivity(
        is_activity=fit.is_activity,
        file_id=fit.file_id,
        sessions=sessions,
        file_parts={name: fit.messages[name] for name in FILE_PARTS if name in fit.messages},
        notes=fit.notes,
        developer_fields=fit.developer_fields,
        session_built=fit.session_built,
        sdk=fit.sdk,
    )
