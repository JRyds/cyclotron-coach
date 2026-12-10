"""First-login setup (D4): the form, the Garmin key (90 days of history then load in the background), then the
goals chat that ends in the coach profile. Not in the menu; it runs once."""

from datetime import date

from fastapi import APIRouter, Depends, Form, Request

from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.garmin import api as garmin
from cyclotron.sync import api as sync
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
ZONES = ("Europe/Berlin", "Europe/Madrid", "Europe/London", "Europe/Paris", "Europe/Stockholm", "UTC")


@router.get("/setup")
def setup_page(request: Request):
    me = need_user(request, setup_done=False)
    return render(request, "setup.html", me=me, zones=ZONES, values={}, errors=[])


@router.post("/setup")
async def setup(request: Request):
    me = need_user(request, setup_done=False)
    form = {k: str(v).strip() for k, v in (await request.form()).items()}
    errors, today = [], date.today()

    def check(label, read):
        try:
            return read()
        except (ValueError, TypeError) as exc:
            errors.append(f"{label}: {exc}")

    born = check("Birth date", lambda: athletes.birth_date(form.get("birth_date", ""), today))
    ftp = check("FTP", lambda: athletes.number(form["ftp"], *athletes.FTP_W)) if form.get("ftp") else None
    max_hr = check("Max HR", lambda: athletes.number(form.get("max_hr", ""), *athletes.MAX_HR_BPM))
    expires = check("Key expiry", lambda: date.fromisoformat(form["key_expires"])) if form.get("key_expires") else None
    if not form.get("name") or form.get("sex") not in ("female", "male") or not form.get("garmin_key"):
        errors.append("Name, sex and the Garmin key are needed.")
    if errors:
        return render(request, "setup.html", me=me, zones=ZONES, values=form, errors=errors)
    athletes.save_profile(me["id"], name=form["name"], time_zone=form.get("time_zone") or ZONES[0], sex=form["sex"],
                          birth_date=born.isoformat(), power_meter=int(form.get("power_meter") == "1"),
                          chest_strap=int(form.get("chest_strap") == "1"))  # fmt: skip
    if ftp:
        athletes.add_value(me["id"], "ftp", ftp, "onboarding", today, method=form.get("ftp_method") or None)
    athletes.add_value(me["id"], "max_hr", max_hr, "onboarding", today, method=form.get("max_hr_method") or None)
    garmin.set_key(me["id"], form["garmin_key"], expires)
    problem = garmin.check_key(me["id"])
    if problem:
        return render(request, "setup.html", me=me, zones=ZONES, values=form,
                      errors=[f"Garmin didn't accept the key: {problem}"])  # fmt: skip
    athletes.mark_onboarded(me["id"])
    sync.on_key_saved(me["id"])
    flash(request, "Saved. Garmin is sending your last 90 days in the background.")
    return go("/setup/chat")


@router.get("/setup/chat")
def chat_page(request: Request):
    me = need_user(request)
    found = coach.thread(me["id"], thread_id=coach.thread_id(me["id"], "onboarding"))
    return render(request, "setup_chat.html", me=me, thread=found, done=athletes.coach_profile(me["id"]) is not None)


@router.post("/setup/chat")
def chat(request: Request, text: str = Form("")):
    me = need_user(request)
    try:
        coach.onboarding(me["id"], text)
    except (coach.CoachError, coach.CoachPaused) as exc:
        flash(request, str(exc))
    return go("/setup/chat#end")
