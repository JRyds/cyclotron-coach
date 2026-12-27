"""Processing one activity (D3 section 6; v1 processing.work_out). Each session is worked out with the values and
ride settings in force on the activity's day. A figure that can't be worked out yet is stored as waiting, never
as zero. Old activities never move unless a dated value or setting changes or PROCESSING_VERSION goes up."""

from datetime import date, timedelta

from cyclotron.activities import api as activities
from cyclotron.analysis import _cycling, _signals, _store, _stored_fields
from cyclotron.analysis._session import HR_DEVICES, PACE_SPORTS, SMART_TRAINERS, SessionData, load
from cyclotron.athletes import api as athletes
from cyclotron.fit import api as fit
from cyclotron.health import api as health
from cyclotron.science import api as science

# 1-3 were v1's; 4: v2's first (own NP, 21 durations, CP efforts, Skiba W', 7-day resting HR); 6: climbs carry
# their average power, % FTP and HR; 7: durability adds 15 kJ/kg step; 8: HR zones switched from Garmin 50-90%
# defaults to Seiler/Olympiatoppen 55/72/82/87/92% (stored rides are worked out again on the next sync, see sync/_work.py).
PROCESSING_VERSION = 8
RESTING_HR_DAYS = 7


def _value(values: dict, kind: str):
    entry = values.get(kind)
    return entry["value"] if entry else None


def resting_hr(athlete_id: int, day: date) -> float | None:
    rows = health.days(athlete_id, day - timedelta(days=RESTING_HR_DAYS - 1), day)
    readings = {date.fromisoformat(r["date"]): r["resting_hr"] for r in rows if r.get("resting_hr")}
    return science.resting_hr_7d(readings, day)


def hr_figures(line: science.Timeline, max_hr: int | None, devices: set, rhr: float | None, sex: str | None) -> dict:
    """Heart rate zone seconds, TRIMP and HR figures (v1). TRIMP waits for 3 resting HR readings (Part B 2)."""
    hr = line.get("hr")
    seconds = science.hr_zone_seconds(hr, max_hr) if hr else None
    trimp = science.trimp(hr, max_hr, rhr, sex) if hr else None
    waiting = None
    if hr and trimp is None:
        waiting = "resting_hr" if rhr is None else "max_hr" if not max_hr else "sex" if not sex else "hr"
    return {
        "max_hr_used_bpm": max_hr, "trimp": trimp, "trimp_waiting": waiting,
        "resting_hr_used_bpm": round(rhr, 1) if trimp is not None else None,
        "max_hr_5s_bpm": science.max_hr_5s(hr) if hr else None,
        "chest_strap": int(bool(devices & HR_DEVICES)),
        "hr_zones": [(zone, *science.hr_range(zone, max_hr), secs) for zone, secs in enumerate(seconds or [])],
    }  # fmt: skip


def bands(result: dict) -> dict | None:
    """Seconds in the three intensity bands, by power zones on rides with power and an FTP, else HR zones (v1)."""
    cycling = result.get("cycling")
    power = [z[3] for z in cycling["power_zones"]] if cycling and cycling["power_zones"] else None
    if power:
        return {"basis": "power", "low_s": sum(power[0:3]), "high_s": sum(power[3:5]), "above_s": sum(power[5:8])}
    hr = [z[3] for z in result["hr"]["hr_zones"]]
    if hr:
        return {"basis": "hr", "low_s": sum(hr[0:3]), "high_s": sum(hr[3:5]), "above_s": sum(hr[5:7])}
    return None


def _workout(sd: SessionData):
    laps = [science.Lap(n, lap.get("wkt_step_index"), science.parse_utc(lap["start_time_utc"]),
                        lap.get("total_timer_time_s")) for n, lap in enumerate(sd.laps) if lap.get("start_time_utc")]  # fmt: skip
    if not sd.steps or not any(lap.step_index is not None for lap in laps):
        return None
    steps = [science.Step(s.get("message_index", n), s.get("intensity"), s.get("duration_type"),
                          s.get("duration_time_s"), s.get("target_type"), s.get("target_value"),
                          s.get("custom_target_value_low"), s.get("custom_target_value_high"))
             for n, s in enumerate(sd.steps)]  # fmt: skip
    return steps, laps


def _execution(sd: SessionData, ftp, max_hr, settings: dict) -> tuple[str | None, dict | None]:
    workout = _workout(sd)
    erg_on = bool(settings.get("erg"))
    erg = sd.indoor and bool(sd.devices & SMART_TRAINERS) and erg_on and workout is not None
    mode = ("erg" if erg else "none") if sd.indoor else None
    if not workout:
        return mode, None
    steps, laps = workout
    spin_up = int(settings.get("spin_up_s") or 0)
    if erg:
        return mode, {"mode": "erg", "spin_up_s": spin_up, "score_pct": None, "steps": [],
                      "completed_pct": science.completed_pct(steps, laps)}  # fmt: skip
    score = science.scored(steps, laps, sd.line.utc, sd.line.get("power"), sd.line.get("hr"), ftp, max_hr, spin_up)
    return mode, {"mode": "scored", "spin_up_s": spin_up, **score, "completed_pct": None}


def _sections(sd: SessionData, sport: str, cycling: dict | None, ftp, max_hr, weight) -> dict | None:
    if not len(sd.line) or not (sd.cycling or sport in PACE_SPORTS):
        return None
    series = dict(sd.line.series)
    fraction = series.pop("fractional_cadence", None)
    if sport in PACE_SPORTS and series.get("cadence"):  # strides to steps per minute, as Connect shows (v1)
        series["cadence"] = [(c + (f or 0)) * 2 if c is not None else None
                             for c, f in zip(series["cadence"], fraction or [None] * len(series["cadence"]), strict=True)]  # fmt: skip
    efforts = [{"start_s": e["start_s"], "duration_s": e["duration_s"]} for e in (cycling or {}).get("efforts", [])]
    return science.build_sections(science.SectionInputs(
        sport=sport, indoor=sd.indoor, series=series, ftp=ftp if sd.cycling else None, max_hr=max_hr,
        weight_kg=weight, climbpro=sd.climbpro, laps=sd.lap_starts if len(sd.lap_starts) > 1 else [],
        lap_noun="step" if sd.steps else "lap", efforts=efforts, stops=sd.stops, pauses=sd.pauses))  # fmt: skip


def process(athlete_id: int, activity_id: int) -> list[dict]:
    """Work out and store every session of one activity; returns the bundles."""
    item = activities.get(athlete_id, activity_id)
    if item is None:
        raise LookupError("No such activity for this athlete")
    day = date.fromisoformat(item["local_date"])
    values = athletes.values_on(athlete_id, day)
    settings = athletes.settings_on(athlete_id, day)
    sex = (athletes.profile(athlete_id) or {}).get("sex")
    ftp, max_hr, weight = _value(values, "ftp"), _value(values, "max_hr"), _value(values, "weight")
    cp = {"cp": _value(values, "cp"), "w_prime_kj": _value(values, "w_prime"), "source": "test"}
    if not cp["cp"] or not cp["w_prime_kj"]:
        rides = _store.cp_from_rides(athlete_id, day)
        cp = {**rides, "source": "rides"} if rides else None
    rhr = _store.locked_resting_hr(athlete_id, activity_id) or resting_hr(athlete_id, day)
    used = {"ftp": ftp, "max_hr": max_hr, "weight": weight, "cp": cp, "sex": sex}
    bundles = []
    for sd in load(athlete_id, activity_id):
        sport = fit.type_name("sport", sd.session.get("sport")) or item["sport"]
        result = {"session_no": sd.no, "sport": sport, "session": sd.session, "indoor": int(sd.indoor),
                  "hr": hr_figures(sd.line, max_hr, sd.devices, rhr, sex), "cycling": None, "execution": None}  # fmt: skip
        mode = None
        if sd.cycling:
            mode, result["execution"] = _execution(sd, ftp, max_hr, settings)
            result["cycling"] = _cycling.figures(sd, ftp, max_hr, cp, mode, weight)
        result["devices"] = _stored_fields.devices(sd.stored.get("device_info", []))
        result["events"] = _stored_fields.event_counts(sd.stored.get("events", []))
        result["garmin_zones"] = _stored_fields.garmin_zone_times(sd.stored.get("time_in_zone", []))
        result["sets"] = sd.stored.get("sets", [])
        result["bands"] = bands(result)
        result["sections"] = _sections(sd, sport, result["cycling"], ftp, max_hr, weight)
        result["signals"] = _signals.signals(sd, result, ftp, max_hr)
        waiting = {k: v for k, v in {"trimp": result["hr"]["trimp_waiting"]}.items() if v}
        _store.save(athlete_id, activity_id, item["local_date"], PROCESSING_VERSION, used,
                    {**settings, "trainer_mode": mode}, result, waiting)  # fmt: skip
        bundles.append(result)
    return bundles
