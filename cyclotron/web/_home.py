"""Home (D4): For you, This morning, Your figures, Intensity mix, Latest activities. Displays only: every figure
comes from athletes, trends, dataprofile, health or coach as those modules worked it out."""

import threading
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.dataprofile import api as dataprofile
from cyclotron.health import api as health
from cyclotron.science import api as science
from cyclotron.sync import api as sync
from cyclotron.trends import api as trends
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
MIX_WINDOWS = {"7": "7 days", "28": "4 weeks", "42": "6 weeks"}  # JP: 7 days, 4 weeks or 6 weeks
LATEST = 5
MORNING = (("rhr", "Resting HR", "resting_hr", "bpm", 1), ("hrv", "HRV overnight", "hrv_overnight_ms", "ms", 1),
           ("sleep_hours", "Sleep", "sleep_s", "h", 3600))  # fmt: skip


def _value(entry: dict | None):
    return entry["value"] if entry else None


def morning(athlete_id: int, today, profile: dict) -> list[dict]:
    found = health.days(athlete_id, today, today)
    row = found[0] if found else {}
    usual = profile.get("recovery") or {}
    out = []
    for key, name, column, unit, scale in MORNING:
        value = row.get(column)
        norm = usual.get(key)
        out.append({"name": name, "unit": unit, "value": None if value is None else round(value / scale, 1),
                    "usual": f"{norm['usual_low']:g}-{norm['usual_high']:g}" if norm else None})  # fmt: skip
    return out


def mix(day: dict | None, chosen: str | None, window: str) -> list[dict]:
    seconds = ((day or {}).get("intensity") or {}).get(window)
    share = science.shares(seconds) if seconds else None
    ranges = science.RANGES.get(chosen) if chosen else None
    return [{"name": name, "zone": zone, "share": share[key] if share else None,
             "target": ranges[key] if ranges else None} for key, name, zone in science.BANDS]  # fmt: skip


@router.get("/")
def home(request: Request, mix_window: str = Query("28", alias="mix")):
    me = need_user(request)
    athlete_id = me["id"]
    sync.on_open(athlete_id)
    today = datetime.now(athletes.zone(athlete_id)).date()
    day = trends.day(athlete_id, today) or (trends.series(athlete_id, None, today) or [None])[-1]
    profile = dataprofile.get(athlete_id, today) or dataprofile.as_of(athlete_id, today)
    values = athletes.values_on(athlete_id, today)
    athlete = athletes.profile(athlete_id) or {}
    window = mix_window if mix_window in MIX_WINDOWS else "28"
    capacity, aerobic = profile.get("capacity") or {}, profile.get("aerobic") or {}
    figures = {
        "ftp": _value(values.get("ftp")), "estimated_ftp": (day or {}).get("estimated_ftp"),
        "cp": _value(values.get("cp")), "w_prime": _value(values.get("w_prime")),
        "cp_from_rides": capacity.get("cp_from_rides"), "max_hr": _value(values.get("max_hr")),
        "weight": values.get("weight"), "vo2max": capacity.get("vo2max"),
        "durability": aerobic.get("durability_latest"), "ef": aerobic.get("ef_6w"), "ef_n": aerobic.get("ef_6w_n"),
    }  # fmt: skip
    return render(
        request, "home.html", me=me, today=today, day=day, figures=figures,
        for_you=coach.needs_you(athlete_id), needs_profile=athletes.coach_profile(athlete_id) is None or not athlete.get("intensity_mix"),
        morning=morning(athlete_id, today, profile), mix=mix(day, athlete.get("intensity_mix"), window),
        mix_window=window, mix_windows=MIX_WINDOWS, chosen_mix=athlete.get("intensity_mix"),
        latest=activities.list(athlete_id)[:LATEST], sync=sync.status(athlete_id),
    )  # fmt: skip


@router.post("/sync")
def refresh(request: Request):
    me = need_user(request)
    if sync.status(me["id"])["syncing"]:
        flash(request, "A sync is already running.")
    else:
        threading.Thread(target=sync.refresh, args=(me["id"],), daemon=True).start()
        flash(request, "Asking Garmin for new activities and readings.")
    return go("/")
