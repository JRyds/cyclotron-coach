"""Settings (D4) in v1's section layout (_sections): coach settings, the Garmin key with its state, the event log (so
a failed coach call or sync can be read), and the admin's Anthropic key, model and sign-up switch. Your numbers,
Coach profile and What your rides show are sections too, in their own files."""

from datetime import date

from fastapi import APIRouter, Depends, Form, Request

from cyclotron.accounts import api as accounts
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.garmin import api as garmin
from cyclotron.platform import api as platform
from cyclotron.settings import api as settings
from cyclotron.sync import api as sync
from cyclotron.web import _numbers, _sections
from cyclotron.web._common import HELP, flash, go, need_user, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
EVENTS = 30  # newest log entries shown in Settings
MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")  # D3 7.3: Opus 5.5 by default (JP), v1's Sonnet 5.5 as the switch


@router.get("/settings")
def settings_page(request: Request):
    """The section list (a phone shows it on its own; a laptop shows Your numbers beside it), as v1."""
    me = need_user(request)
    return _sections.page(request, me, "numbers", list_only=True, **_numbers.context(me))


@router.get("/settings/coach")
def coach_section(request: Request):
    me = need_user(request)
    return _sections.page(request, me, "coach", coach_settings=athletes.coach_settings(me["id"]),
                          options=athletes.COACH_SETTINGS, help=HELP)  # fmt: skip


@router.get("/settings/garmin")
def garmin_section(request: Request):
    me = need_user(request)
    return _sections.page(request, me, "garmin", status=sync.status(me["id"]))


@router.get("/settings/log")
def log_section(request: Request):
    me = need_user(request)
    admin = accounts.is_admin(me["id"])
    events = platform.recent(me["id"], EVENTS) + (platform.recent(None, EVENTS) if admin else [])
    events.sort(key=lambda e: (e["utc"], e["id"]), reverse=True)
    return _sections.page(request, me, "log", events=events[:EVENTS])


@router.get("/settings/anthropic")
def anthropic_section(request: Request):
    me = need_user(request)
    if not accounts.is_admin(me["id"]):
        return go("/settings")
    return _sections.page(request, me, "anthropic", model=settings.get("coach_model") or coach.DEFAULT_MODEL,
                          models=MODELS, has_anthropic_key=bool(settings.anthropic_key()),
                          signup_open=settings.get("signup_open", "1"))  # fmt: skip


@router.post("/settings/coach")
async def save_coach_settings(request: Request):
    me = need_user(request)
    form = await request.form()
    athletes.set_coach_settings(me["id"], {k: form[k] for k in ("input_level", "detail", "encouragement") if k in form})
    flash(request, "Coach settings saved.")
    return go("/settings/coach")


@router.post("/settings/garmin")
def save_garmin_key(request: Request, key: str = Form(...), expires: str = Form("")):
    me = need_user(request)
    garmin.set_key(me["id"], key.strip(), date.fromisoformat(expires) if expires else None)
    problem = garmin.check_key(me["id"])
    flash(request, f"Garmin didn't accept the key: {problem}" if problem else "Garmin key saved.")
    if not problem:
        sync.on_key_saved(me["id"])
    return go("/settings/garmin")


@router.post("/settings/anthropic")
def save_anthropic(request: Request, key: str = Form(""), model: str = Form(""), signup: str = Form("")):
    me = need_user(request)
    if not accounts.is_admin(me["id"]):
        return go("/settings")
    if key.strip():
        ok, words = coach.test_key(key.strip())
        if ok:
            settings.set("anthropic_key", key.strip())
        flash(request, words)
    if model in MODELS:
        settings.set("coach_model", model)
    settings.set("signup_open", "1" if signup else "0")
    return go("/settings/anthropic")


@router.post("/settings/anthropic/test")
def test_anthropic(request: Request):
    """Test the saved key with one small call, without changing anything (v1 settings/anthropic-key.html)."""
    me = need_user(request)
    if accounts.is_admin(me["id"]) and settings.anthropic_key():
        flash(request, coach.test_key(settings.anthropic_key())[1])
    return go("/settings/anthropic")
