"""One stored session as the inputs the figures are worked out from (v1 activity_store.session_timeline,
processing._workout and _devices, coach_timeline.inputs). Reads activities only through its api."""

from dataclasses import dataclass, field

from cyclotron.activities import api as activities
from cyclotron.science import api as science

# v1 coach_timeline.py: the calculation series plus temperature and running cadence's fraction.
FIELDS = {**science.FIELDS, "temp": "temperature_c", "fractional_cadence": "fractional_cadence_rpm"}
PACE_SPORTS = ("running", "hiking", "walking")
CLIMBPRO_START, CLIMBPRO_COMPLETE = 1, 2  # Garmin's climb_pro_event: approach 0, start 1, complete 2
# v1 processing.py
CYCLING = 2  # Garmin's sport code
INDOOR_SUB_SPORTS = ("indoor_cycling", "virtual_activity")  # Garmin's activity types (names) at sync
INDOOR_SUB_SPORT_CODES = (6, 58)  # indoor_cycling, virtual_activity in the file
HR_DEVICES = {(1, 120), (0, 120), (3, 1), (2, 1)}  # (source_type, device_type): ANT/ANT+ heart_rate, BLE heart_rate
SMART_TRAINERS = {(1, 17), (0, 17), (3, 7), (2, 7)}  # ANT+ fitness_equipment, BLE bike_trainer


@dataclass
class SessionData:
    no: int
    session: dict
    line: science.Timeline
    spans: list[tuple[int, int]]
    laps: list[dict]
    lap_starts: list[int]
    climbpro: list[tuple[int, int]]
    stops: list[dict]
    pauses: list[int]
    devices: set[tuple[int, int]]
    steps: list[dict] = field(default_factory=list)
    stored: dict = field(default_factory=dict)  # Garmin's stored parts the bundle shows as they are

    @property
    def cycling(self) -> bool:
        return self.session.get("sport") == CYCLING

    @property
    def indoor(self) -> bool:
        return self.session.get("sub_sport") in INDOOR_SUB_SPORT_CODES

    def moving(self) -> list[bool] | None:
        """Per timer second: moving unless slower than the standing-still line (NP's pauses rule, D2 section 2)."""
        return _moving(self.line.get("speed"), self.line.get("power"))


def _moving(speed: list | None, power: list | None) -> list[bool] | None:
    """Still only when slower than the standing-still line and not pedalling: a trainer or a watch often writes
    speed 0 while the rider pedals (real-ride check, 15 Dec). Zeros while moving (coasting) still count (D2 2)."""
    if not speed:
        return None
    power = power or [None] * len(speed)
    return [v is None or v * 3.6 >= science.STILL_KPH or bool(p) for v, p in zip(speed, power, strict=False)]


def _records(columns: dict[str, list]) -> list[dict]:
    names = list(columns)
    return [dict(zip(names, row, strict=True)) for row in zip(*columns.values(), strict=True)] if names else []


def _climbpro(messages: list[dict], spans) -> list[tuple[int, int]]:
    """ClimbPro climbs on timer time: each start paired with the next complete, by time (v1)."""
    out, start = [], None
    for m in sorted((m for m in messages if m.get("utc") is not None), key=lambda m: m["utc"]):
        at = science.timer_offset(spans, m["utc"])
        if m.get("climb_pro_event") == CLIMBPRO_START:
            start = at
        elif m.get("climb_pro_event") == CLIMBPRO_COMPLETE and start is not None:
            out.append((start, at))
            start = None
    return out


def load(athlete_id: int, activity_id: int) -> list[SessionData]:
    item = activities.get(athlete_id, activity_id)
    if item is None:
        raise LookupError("No such activity for this athlete")
    out = []
    for part in item["parts"]:
        no, session = part["session_no"], part["session_json"]
        records = _records(activities.streams(athlete_id, activity_id, no))
        events = [(e["utc"], e["event_type"]) for e in part["events_json"]
                  if e.get("event") == 0 and e.get("utc") is not None and e.get("event_type") is not None]  # fmt: skip
        line = science.build_timeline(records, events, FIELDS)
        start = science.parse_utc(session["start_time_utc"]) if session.get("start_time_utc") else None
        if start is None and line.utc:
            start = line.utc[0]
        spans = science.timer_spans(events, start or 0, (start or 0) + int(session.get("total_elapsed_time_s") or 0))
        moving = _moving(line.get("speed"), line.get("power"))
        still_kph = [None if m else 0.0 for m in moving] if moving else None  # stops: the same still seconds as NP
        stops = science.find_stops(spans, still_kph, len(line)) if len(line) else []
        laps = [lap for lap in part["laps_json"] if lap.get("utc") is not None or lap.get("start_time_utc")]
        lap_starts = [science.timer_offset(spans, science.parse_utc(lap["start_time_utc"]))
                      for lap in laps if lap.get("start_time_utc")]  # fmt: skip
        devices = {(d["source_type"], d["device_type"]) for d in part["device_json"]
                   if d.get("source_type") is not None and d.get("device_type") is not None}  # fmt: skip
        out.append(
            SessionData(
                no=no,
                session=session,
                line=line,
                spans=spans,
                laps=laps,
                lap_starts=lap_starts,
                climbpro=_climbpro(part["climbpro_json"], spans),
                stops=[{k: s[k] for k in ("at_s", "seconds", "width_s", "kind")} for s in stops],
                pauses=[science.timer_offset(spans, end) for (_, end), _ in zip(spans, spans[1:], strict=False)],
                devices=devices,
                steps=part["workout_steps_json"],
            )  # fmt: skip
        )
    return out
