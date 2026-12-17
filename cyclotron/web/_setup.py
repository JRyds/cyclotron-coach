"""First-login setup (Step 1 of 8): account numbers and Garmin key, then the 8-step onboarding wizard."""

from datetime import date

from fastapi import APIRouter, Depends, Request

from cyclotron.athletes import api as athletes
from cyclotron.garmin import api as garmin
from cyclotron.sync import api as sync
from cyclotron.web._common import flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
ZONES = ("Europe/Berlin", "Europe/Madrid", "Europe/London", "Europe/Paris", "Europe/Stockholm", "UTC")
FTP_METHOD_LABELS = (
    ("test_20m", "A 20-minute test"),
    ("ramp_test", "A ramp test"),
    ("other_test", "Another test"),
    ("hard_ride", "From a hard ride or race"),
    ("guess", "My own guess"),
)
MAX_HR_METHOD_LABELS = (
    ("max_test", "A max test"),
    ("hard_ride", "Highest seen on a hard ride or race"),
    ("guess", "My own guess"),
)


def _ctx(me: dict, values: dict, errors: list[str]) -> dict:
    return {
        "me": me,
        "zones": ZONES,
        "ftp_methods": FTP_METHOD_LABELS,
        "max_hr_methods": MAX_HR_METHOD_LABELS,
        "values": values,
        "errors": errors,
    }


@router.get("/setup")
def setup_page(request: Request):
    me = need_user(request, setup_done=False)
    return render(request, "setup.html", **_ctx(me, {}, []))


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

    name = form.get("name", "")
    if not name:
        errors.append("Name is required.")
    elif len(name) > 60:
        errors.append("Name must be 60 characters or fewer.")
    if form.get("sex") not in ("female", "male"):
        errors.append("Choose Sex.")
    born = check("Birth date", lambda: athletes.birth_date(form.get("birth_date", ""), today))
    weight = check("Weight", lambda: athletes.number(form.get("weight", ""), *athletes.WEIGHT_KG, whole=False))
    ftp = check("FTP", lambda: athletes.number(form["ftp"], *athletes.FTP_W)) if form.get("ftp") else None
    ftp_method = form.get("ftp_method") or ""
    if ftp is not None and ftp_method not in athletes.FTP_METHODS:
        errors.append("Choose how you know your FTP (or leave FTP empty).")
    max_hr = check("Max HR", lambda: athletes.number(form.get("max_hr", ""), *athletes.MAX_HR_BPM))
    max_hr_method = form.get("max_hr_method") or ""
    if max_hr_method not in athletes.MAX_HR_METHODS:
        errors.append("Choose how you know your max heart rate.")
    if not form.get("garmin_key"):
        errors.append("Garmin Personal API key is required.")
    expires = check("Key expiry", lambda: date.fromisoformat(form["key_expires"])) if form.get("key_expires") else None
    if errors:
        return render(request, "setup.html", **_ctx(me, form, errors))
    athletes.save_profile(me["id"], name=name, time_zone=form.get("time_zone") or ZONES[0], sex=form["sex"],
                          birth_date=born.isoformat(), power_meter=int(form.get("power_meter") == "1"),
                          chest_strap=int(form.get("chest_strap") == "1"))  # fmt: skip
    athletes.add_value(me["id"], "weight", weight, "onboarding", today)
    if ftp is not None:
        athletes.add_value(me["id"], "ftp", ftp, "onboarding", today, method=ftp_method)
    athletes.add_value(me["id"], "max_hr", max_hr, "onboarding", today, method=max_hr_method)
    garmin.set_key(me["id"], form["garmin_key"], expires)
    problem = garmin.check_key(me["id"])
    if problem:
        return render(request, "setup.html", **_ctx(me, form, [f"Garmin didn't accept the key: {problem}"]))
    athletes.mark_onboarded(me["id"])
    sync.on_key_saved(me["id"])
    flash(request, "Saved. Garmin is sending your last 90 days in the background.")
    return go("/setup/profile")
