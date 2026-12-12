"""Log in, log out and sign up (v1 routes/accounts.py). The first account is the admin; sign-up closes itself
once the second account is made, and the admin can reopen it in Settings (v1 signup_open)."""

from datetime import datetime

from fastapi import APIRouter, Depends, Form, Request

from cyclotron.accounts import api as accounts
from cyclotron.settings import api as settings
from cyclotron.web._common import flash, go, render, verify_csrf

router = APIRouter(dependencies=[Depends(verify_csrf)])


CLOSE_AT = 2  # JP and Sofia


def signup_open() -> bool:
    return accounts.count() == 0 or settings.get("signup_open", "1") == "1"


@router.get("/login")
def login_page(request: Request):
    if accounts.count() == 0:
        return go("/signup")
    return render(request, "login.html", signup_open=signup_open())


@router.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    result = accounts.verify(username, password)
    if result.user_id is None:
        if result.refused == "locked":
            until = datetime.fromisoformat(result.locked_until_utc).astimezone().strftime("%H:%M")
            error = f"Too many failed attempts. Try again after {until}."
        else:
            error = "Username or password not recognised."
        return render(request, "login.html", error=error, username=username, signup_open=signup_open())
    request.session.clear()
    request.session["user_id"] = result.user_id
    return go("/")


@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return go("/login")


@router.get("/signup")
def signup_page(request: Request):
    if not signup_open():
        return go("/login")
    return render(request, "signup.html", first=accounts.count() == 0)


@router.post("/signup")
def signup(request: Request, username: str = Form(...), password: str = Form(...), again: str = Form(...)):
    if not signup_open():
        return go("/login")
    error = None
    if password != again:
        error = "The two passwords don't match."
    else:
        try:
            user_id = accounts.create(username, password, is_admin=accounts.count() == 0)
        except ValueError as exc:
            error = str(exc)
    if error:
        return render(request, "signup.html", error=error, username=username, first=accounts.count() == 0)
    if accounts.count() >= CLOSE_AT:
        settings.set("signup_open", "0")  # closes itself at the second account; the admin can reopen it in Settings
    request.session.clear()
    request.session["user_id"] = user_id
    flash(request, "Account made. Now the first-login setup.")
    return go("/setup")
