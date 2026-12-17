"""Settings > Your numbers (D4 Settings): FTP, max HR and set HR, each dated and with how it is known; the zones
as % with watts and bpm, and the reminder to copy them into Garmin (v1 settings/ftp.html, figures.html,
set-hr.html). A change applies from today; the rides from today and the trends are worked out again."""

from datetime import datetime

from fastapi import APIRouter, Depends, Request

from cyclotron.athletes import api as athletes
from cyclotron.science import api as science
from cyclotron.sync import api as sync
from cyclotron.trends import api as trends
from cyclotron.web import _sections
from cyclotron.web._common import flash, go, need_user, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
FTP_CHECK_FACTOR = 1.2  # our own (matches coach._plan_part.FTP_CHECK_FACTOR)
SOURCES = {"settings": "set by you here", "onboarding": "set by you at setup", "manual": "set by you here",
           "test": "from a test ride", "ride": "from a ride you confirmed", "suggestion": "from a suggestion you "
           "accepted", "coach": "from the coach, accepted by you", "chat": "from your setup chat"}  # fmt: skip


def _zones(ftp: int | None, max_hr: int | None) -> dict:
    """Power Z1-Z7 and heart rate Z1-Z5 with name, % and range, from science's one set of edges."""
    power, hr = [], []
    if ftp:
        pcts = (0, *science.POWER_PERCENTS)
        for z in range(1, science.POWER_ZONES + 1):
            low, high = science.power_range(z, ftp)
            if z == 1:
                pct = f"up to {pcts[1] - 1}%"
            elif z == science.POWER_ZONES:
                pct = f"{pcts[z - 1]}% and up"
            else:
                pct = f"{pcts[z - 1]}-{pcts[z] - 1}%"
            power.append((z, science.POWER_NAMES[z - 1], pct, f"{low}-{high} W" if high else f"{low} W and up"))
    if max_hr:
        pcts = (*science.HR_PERCENTS, 100)
        for z in range(1, science.HR_ZONES + 1):
            low, high = science.hr_range(z, max_hr)
            hr.append((z, science.HR_NAMES[z - 1], f"{pcts[z - 1]}-{pcts[z]}%", f"{low}-{high} bpm"))
    return {"power": power, "hr": hr}


def _entry(entry: dict | None) -> dict | None:
    if not entry:
        return None
    return {**entry, "how": entry.get("method") or SOURCES.get(entry.get("source"), entry.get("source"))}


def _default_set_hr(max_hr: int | None) -> int | None:
    if not max_hr:
        return None
    floors = science.hr_floors(max_hr)
    return (floors[1] + floors[2] + 1) // 2


def context(me: dict) -> dict:
    """What the Your numbers section shows (also the section Settings opens on)."""
    today = datetime.now(athletes.zone(me["id"])).date()
    values = athletes.values_on(me["id"], today)
    ftp, max_hr, cp = (_entry(values.get(k)) for k in ("ftp", "max_hr", "cp"))
    day = trends.day(me["id"], today) or {}
    override = athletes.settings_on(me["id"], today).get("set_hr")
    set_hr = int(override) if override else (day.get("set_hr") or _default_set_hr(max_hr and max_hr["value"]))
    est = day.get("estimated_ftp")
    ftp_suggestion = None
    if ftp and isinstance(est, dict) and est.get("value") and ftp["value"] > FTP_CHECK_FACTOR * est["value"]:
        ftp_suggestion = {"from_rides": est["value"], "date": est.get("from")}
    return {"ftp": ftp, "max_hr": max_hr, "cp": cp, "w_prime": values.get("w_prime"), "set_hr": set_hr,
            "override": override, "suggested_hr": trends.suggested_hr(me["id"]), "ftp_suggestion": ftp_suggestion,
            "zones": _zones(ftp and ftp["value"], max_hr and max_hr["value"])}  # fmt: skip


@router.get("/settings/numbers")
def numbers_page(request: Request):
    me = need_user(request)
    return _sections.page(request, me, "numbers", **context(me))


@router.post("/settings/numbers")
async def save_numbers(request: Request):
    me = need_user(request)
    form = {k: str(v).strip() for k, v in (await request.form()).items()}
    today = datetime.now(athletes.zone(me["id"])).date()
    current = athletes.values_on(me["id"], today)
    changed = []
    try:
        for kind, limits, words in (("ftp", athletes.FTP_W, "FTP"), ("max_hr", athletes.MAX_HR_BPM, "Max HR")):
            if not form.get(kind):
                continue
            value = athletes.number(form[kind], *limits)
            if (current.get(kind) or {}).get("value") != value:
                athletes.add_value(me["id"], kind, value, "settings", today, method=form.get(f"{kind}_method") or None)
                changed.append(words)
        if "set_hr" in form:
            value = athletes.number(form["set_hr"], *athletes.SET_HR_BPM) if form["set_hr"] else None
            if value != athletes.settings_on(me["id"], today).get("set_hr"):
                athletes.set_ride_setting(me["id"], "set_hr", value, today)
                changed.append("Set HR")
    except (ValueError, TypeError) as exc:
        flash(request, str(exc))
        return go("/settings/numbers")
    if changed:
        sync.on_values_changed(me["id"], today)
        flash(request, f"{', '.join(changed)} saved from today. Copy the new figures into Garmin (see below).")
    else:
        flash(request, "Nothing changed.")
    return go("/settings/numbers")
