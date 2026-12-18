"""Home (D4): For you, Last night, Your figures, Intensity mix, Latest activities. Displays only: every figure
comes from athletes, trends, dataprofile, health or coach as those modules worked it out."""

import threading
from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, Form, Query, Request

from cyclotron.activities import api as activities
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.dataprofile import api as dataprofile
from cyclotron.health import api as health
from cyclotron.platform import api as platform
from cyclotron.science import api as science
from cyclotron.sync import api as sync
from cyclotron.trends import api as trends
from cyclotron.web import _rows
from cyclotron.web._activity import with_state
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
MIX_WINDOWS = {"7": "7 days", "28": "4 weeks", "42": "6 weeks"}  # JP: 7 days, 4 weeks or 6 weeks
LATEST = 5
SYNC_KINDS = ("activities", "health", "history", "processing", "background")  # event kinds a sync writes
ERROR_LOOKBACK = 100  # newest events read for the last day's sync errors
MORNING = (("rhr", "Resting HR", "resting_hr", "bpm", 1), ("hrv", "HRV overnight", "hrv_overnight_ms", "ms", 1),
           ("sleep_hours", "Sleep", "sleep_s", "h", 3600), ("breathing", "Breathing rate", "breathing_brpm", "brpm", 1))  # fmt: skip


HISTORY_KEYS = {
    "rhr": "resting_hr",
    "hrv": "hrv",
    "sleep_hours": "sleep",
    "breathing": "breathing",
}  # each morning reading's history page


def _value(entry: dict | None):
    return entry["value"] if entry else None


def morning(athlete_id: int, today, profile: dict) -> tuple[list[dict], str | None]:
    rows = list(reversed(health.days(athlete_id, today - timedelta(days=365), today)))
    since_60 = (today - timedelta(days=59)).isoformat()
    usual = profile.get("recovery") or {}
    out, latest_dates = [], []
    for key, name, column, unit, scale in MORNING:
        hit = next((r for r in rows if r.get(column) is not None), None)
        value = hit[column] if hit else None
        if hit:
            latest_dates.append(hit["date"])
        norm = usual.get(key)
        if not norm:
            vals = [r[column] / scale for r in rows if r["date"] >= since_60 and r.get(column) is not None]
            if vals:
                norm = {
                    "usual_low": round(science.percentile(vals, 0.2), 1),
                    "usual_high": round(science.percentile(vals, 0.8), 1),
                }
        usual_text = None
        if norm:
            low, high = (
                (round(norm["usual_low"]), round(norm["usual_high"]))
                if scale == 1
                else (norm["usual_low"], norm["usual_high"])
            )
            usual_text = f"{low:g}-{high:g}"
        out.append({"key": HISTORY_KEYS[key], "name": name, "unit": unit,
                    "value": None if value is None else (round(value) if scale == 1 else round(value / scale, 1)),
                    "usual": usual_text})  # fmt: skip
    newest = max(latest_dates) if latest_dates else None
    stale_date = newest if newest and newest < today.isoformat() else None
    return out, stale_date


def warnings(athlete_id: int, values: dict, garmin_status: dict) -> dict:
    """Home's status lines (v1 home.html): the Garmin key when not fine, sync errors in the last day, figures
    missing for the zones, and a data folder that can't be written."""
    since = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    errors = [e for e in platform.recent(athlete_id, ERROR_LOOKBACK)
              if e["level"] == "error" and e["kind"] in SYNC_KINDS and e["utc"] >= since]  # fmt: skip
    missing = [name for kind, name in (("ftp", "FTP"), ("max_hr", "max heart rate")) if not values.get(kind)]
    return {"garmin": garmin_status if garmin_status["level"] != "ok" else None, "errors": len(errors),
            "missing": missing, "storage_ok": platform.data_writable()}  # fmt: skip


def ago(utc_text: str | None) -> str | None:
    """'3 minutes ago', '2 hours ago', '4 days ago' (v1 views.ago)."""
    if not utc_text:
        return None
    seconds = (datetime.now(UTC) - datetime.fromisoformat(utc_text.replace("Z", "+00:00"))).total_seconds()
    for size, word in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            n = int(seconds // size)
            return f"{n} {word}{'s' if n != 1 else ''} ago"
    return "just now"


def mix(day: dict | None, chosen: str | None, window: str) -> list[dict]:
    seconds = ((day or {}).get("intensity") or {}).get(window)
    share = science.shares(seconds) if seconds else None
    ranges = science.RANGES.get(chosen) if chosen else None
    return [{"name": name, "zone": zone, "share": share[key] if share else None,
             "target": ranges[key] if ranges else None} for key, name, zone in science.BANDS]  # fmt: skip


def phase_view(athlete_id: int, today: date) -> dict | None:
    """Compact active training phase summary for Home and Progress (zero AI tokens)."""
    rm = coach.roadmap_summary(athlete_id, today)
    if not rm:
        return None
    cur = rm.get("this_week")
    blocks = [b["block"] for b in rm.get("upcoming_blocks") or []]
    if not cur and not blocks:
        return None
    parts: list[str] = []
    if cur:
        parts.append(cur["block_label"])
        parts.append(f"Week {cur['week_in_block']} of {cur['block_weeks']}")
    if rm.get("weeks_to_goal") is not None:
        wks = round(rm["weeks_to_goal"])
        parts.append(f"{rm['goal']} this week" if wks == 0 else f"{wks} week{'s' if wks != 1 else ''} to {rm['goal']}")
    elif rm.get("goal") and not cur:
        parts.append(rm["goal"])
    return {
        "line": " · ".join(parts) if parts else rm["goal"],
        "focus": cur["focus"] if cur else None,
        "goal": rm["goal"],
        "trail": " → ".join(blocks) if len(blocks) > 1 else None,
    }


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
    status = sync.status(athlete_id)
    figures = {
        "ftp": _value(values.get("ftp")), "estimated_ftp": (day or {}).get("estimated_ftp"),
        "cp": _value(values.get("cp")), "w_prime": _value(values.get("w_prime")),
        "cp_from_rides": capacity.get("cp_from_rides"), "max_hr": _value(values.get("max_hr")),
        "weight": values.get("weight"), "vo2max": capacity.get("vo2max"),
        "durability": aerobic.get("durability_latest"), "ef": aerobic.get("ef_6w"), "ef_n": aerobic.get("ef_6w_n"),
    }  # fmt: skip
    morning_rows, morning_stale = morning(athlete_id, today, profile)
    return render(
        request, "home.html", me=me, today=today, day=day, figures=figures,
        for_you=coach.needs_you(athlete_id), break_answers=BREAK_ANSWERS, needs_profile=athletes.coach_profile(athlete_id) is None or not athlete.get("intensity_mix"),
        morning=morning_rows, morning_stale=morning_stale, mix=mix(day, athlete.get("intensity_mix"), window),
        mix_window=window, mix_windows=MIX_WINDOWS, chosen_mix=athlete.get("intensity_mix"),
        latest=[_rows.row(a) for a in with_state(athlete_id, activities.list(athlete_id)[:LATEST])], sync=status, synced_ago=ago(status["last_open_sync_utc"]),
        warn=warnings(athlete_id, values, status["garmin"]), phase=phase_view(athlete_id, today),
    )  # fmt: skip


BREAK_ANSWERS = {"easy_week": "Easy week", "training_break": "Training break", "illness": "Illness", "other": "Other"}


@router.post("/breaks/{break_id}")
def answer_break(request: Request, break_id: int, kind: str = Form(...)):
    """For you: one tap says what a break was (trends.answer_break works the figures out again). No coach call."""
    me = need_user(request)
    if kind not in BREAK_ANSWERS:
        return go("/")
    try:
        trends.answer_break(me["id"], break_id, kind)
    except LookupError:
        pass
    return go("/")


@router.post("/sync")
def refresh(request: Request):
    me = need_user(request)
    if sync.status(me["id"])["syncing"]:
        flash(request, "A sync is already running.")
    else:
        threading.Thread(target=sync.refresh, args=(me["id"],), daemon=True).start()
        flash(request, "Asking Garmin for new activities and readings.")
    return go("/")
