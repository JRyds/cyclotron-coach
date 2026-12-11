"""Settings (D4): coach settings, links to Your numbers and What the coach knows, the Garmin key with its state,
the event log (so a failed coach call or sync can be read), the version, and the admin's Anthropic key, model and
sign-up switch."""

from datetime import date

from fastapi import APIRouter, Depends, Form, Request

from cyclotron.accounts import api as accounts
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.garmin import api as garmin
from cyclotron.platform import api as platform
from cyclotron.settings import api as settings
from cyclotron.sync import api as sync
from cyclotron.web._common import HELP, flash, go, need_user, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])
EVENTS = 30  # newest log entries shown in Settings
MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")  # D3 7.3: Opus 5.5 by default (JP), v1's Sonnet 5.5 as the switch


@router.get("/settings")
def settings_page(request: Request):
    me = need_user(request)
    return render(request, "settings.html", me=me, admin=accounts.is_admin(me["id"]), status=sync.status(me["id"]),
                  coach_settings=athletes.coach_settings(me["id"]), options=athletes.COACH_SETTINGS, help=HELP,
                  model=settings.get("coach_model") or coach.DEFAULT_MODEL, models=MODELS,
                  has_anthropic_key=bool(settings.anthropic_key()), signup_open=settings.get("signup_open", "1"),
                  events=platform.recent(me["id"], EVENTS), shared_events=platform.recent(None, EVENTS)
                  if accounts.is_admin(me["id"]) else [])  # fmt: skip


@router.post("/settings/coach")
async def save_coach_settings(request: Request):
    me = need_user(request)
    form = await request.form()
    athletes.set_coach_settings(me["id"], {k: form[k] for k in ("input_level", "detail", "encouragement") if k in form})
    flash(request, "Coach settings saved.")
    return go("/settings")


@router.post("/settings/garmin")
def save_garmin_key(request: Request, key: str = Form(...), expires: str = Form("")):
    me = need_user(request)
    garmin.set_key(me["id"], key.strip(), date.fromisoformat(expires) if expires else None)
    problem = garmin.check_key(me["id"])
    flash(request, f"Garmin didn't accept the key: {problem}" if problem else "Garmin key saved.")
    if not problem:
        sync.on_key_saved(me["id"])
    return go("/settings")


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
    return go("/settings")


@router.post("/settings/anthropic/test")
def test_anthropic(request: Request):
    """Test the saved key with one small call, without changing anything (v1 settings/anthropic-key.html)."""
    me = need_user(request)
    if accounts.is_admin(me["id"]) and settings.anthropic_key():
        flash(request, coach.test_key(settings.anthropic_key())[1])
    return go("/settings")
