"""Shared web helpers: templates, rendering, the signed-in athlete, flash messages and form protection (v1 web.py).

Pages only display; figures come from other modules' interfaces and coaching from coach.
"""

import hashlib
import hmac
import re
import secrets
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from cyclotron.accounts import api as accounts
from cyclotron.athletes import api as athletes
from cyclotron.coach import api as coach
from cyclotron.platform import api as platform
from cyclotron.science import api as science
from cyclotron.web import _icons

HERE = Path(__file__).parent
VERSION = platform.VERSION
# One line per option, from v1's wording (profile/coach.html, preferences.html, indoor.html), adapted to v2 where
# detail sets how many sections a note has (D2 coaching methods). Used by the profile form and Settings.
HELP = {
    "input_level": "Reviews only: reviews your rides and answers you, never suggests what to ride. Questions: also "
    "asks questions that help you decide. Suggestions: also proposes changes, and you accept or decline each one.",
    "detail": "How much a full note covers: brief, one section; standard, two; full, three.",
    "encouragement": "Praise only, not tone. Measured: records and clear improvements, always with what they rest on. "
    "Moderate: also steady, consistent work. Plenty: good sessions often.",
    "intensity_mix": "Pyramidal: mostly easy, some tempo and threshold, a little above. Polarised: mostly easy, the "
    "rest hard, little in between. Threshold: a lot of tempo and threshold. Home tracks your rides against it.",
    "erg": "ERG mode means your trainer holds the target power for you. It decides how workout rides are scored.",
}
templates = Jinja2Templates(directory=HERE / "templates")
_HASHES: dict[str, tuple[tuple[int, int], str]] = {}


def static(name: str) -> str:
    """URL of a file in static/ with a short hash of its content, so a changed file is never served from cache."""
    path = HERE / "static" / name
    stat = path.stat()
    stamp = (stat.st_mtime_ns, stat.st_size)
    if _HASHES.get(name, (None,))[0] != stamp:
        _HASHES[name] = (stamp, hashlib.sha256(path.read_bytes()).hexdigest()[:10])
    return f"/static/{name}?v={_HASHES[name][1]}"


templates.env.globals["static"] = static


def user(request: Request) -> dict | None:
    user_id = request.session.get("user_id")
    found = accounts.user(user_id) if user_id else None
    return found if found and not found["disabled"] else None


def onboarded(user_id: int) -> bool:
    found = athletes.profile(user_id)
    return bool(found and found.get("onboarded_utc"))


def render(request: Request, name: str, **context) -> HTMLResponse:
    context.setdefault("me", user(request))
    context["flash"] = request.session.pop("flash", None)
    context["version"] = VERSION
    context["csrf_token"] = csrf_token(request)
    context["coach_paused"] = coach.paused_reason() if context["me"] else None
    return templates.TemplateResponse(request, name, context)


def flash(request: Request, message: str) -> None:
    request.session["flash"] = message


def go(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


class NeedsLogin(Exception):
    """Raised by need_user; the app sends the browser to the login page."""

    def __init__(self, to: str = "/login"):
        self.to = to


def need_user(request: Request, setup_done: bool = True) -> dict:
    """The signed-in user, or a redirect to login (or to first-login setup while it isn't done)."""
    found = user(request)
    if found is None:
        raise NeedsLogin()
    if setup_done and not onboarded(found["id"]):
        raise NeedsLogin("/setup")
    return found


# ---------- form protection (CSRF), as v1: a random token in the signed session, sent back by every form ----------


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


async def verify_csrf(request: Request) -> None:
    if request.method != "POST":
        return
    sent = (await request.form()).get("csrf_token")
    expected = request.session.get("csrf")
    if not isinstance(sent, str) or not expected or not hmac.compare_digest(sent, expected):
        raise HTTPException(status_code=403, detail="This form has expired. Go back, reload the page and try again.")


# ---------- filters ----------


def duration(seconds) -> str:
    """Connect's h:mm:ss, rounded half up (science.clock); a dash when there is none."""
    return "-" if seconds is None else science.clock(seconds)


def figure(value, places: int = 0) -> str:
    if value is None:
        return "–"
    return f"{value:.{places}f}" if places else str(round(value))


def day_text(value) -> str:
    if not value:
        return ""
    return datetime.fromisoformat(str(value)[:10]).strftime("%a %d %b %Y")


def steps(text) -> list[str]:
    """ "1. Warm up. 2. Start at 50 W." as its numbered steps, for a list; text without numbers stays one item."""
    parts = [p.strip() for p in re.split(r"(?:^|\s)\d{1,2}\.\s+", str(text or "")) if p.strip()]
    return parts or [str(text or "")]


def short_day(value) -> str:
    """v1's list date: "Thu 10 Dec"."""
    if not value:
        return ""
    return datetime.fromisoformat(str(value)[:10]).strftime("%a %d %b")


templates.env.filters["duration"] = duration
templates.env.filters["short_day"] = short_day
templates.env.filters["list_day"] = lambda v: f"{datetime.fromisoformat(str(v)[:10]):%d %b}".lstrip("0") if v else ""
templates.env.globals["ui"] = lambda key, cls="": Markup(_icons.ui(key, cls))
templates.env.globals["sport_icon"] = lambda sport: Markup(_icons.sport_icon(sport))
templates.env.globals["card_icon"] = lambda key: Markup(_icons.card_icon(key))
templates.env.filters["steps"] = steps
templates.env.filters["figure"] = figure
templates.env.filters["day"] = day_text
templates.env.filters["km"] = lambda m: "-" if m is None else science.km(m) or "0.0 km"
