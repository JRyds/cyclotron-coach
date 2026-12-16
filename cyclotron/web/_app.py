"""The FastAPI app (v1 main.py): migrations at start, signed session cookies, the static files, the background
thread, a health check for ZimaOS, and the routes."""

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

from cyclotron.platform import api as platform
from cyclotron.sync import api as sync
from cyclotron.web import (
    _activity,
    _auth,
    _calendar,
    _calendar_notes,
    _calendar_sessions,
    _coach_chat,
    _history,
    _home,
    _numbers,
    _profile,
    _progress,
    _rider,
    _settings,
    _setup,
    _workouts,
)
from cyclotron.web._common import HERE, NeedsLogin, go, render

SESSION_DAYS = 30  # how long a login lasts on a device


def create_app(background: bool = True) -> FastAPI:
    platform.migrate_all()
    stop = threading.Event()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if background:
            sync.start_background(stop)
        yield
        stop.set()

    app = FastAPI(title="CycloTron Coach", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.add_middleware(SessionMiddleware, secret_key=platform.session_secret(), max_age=SESSION_DAYS * 86400,
                       same_site="lax", https_only=False)  # fmt: skip
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    for module in (
        _auth,
        _setup,
        _profile,
        _home,
        _history,
        _numbers,
        _progress,
        _rider,
        _activity,
        _calendar,
        _calendar_sessions,
        _calendar_notes,
        _workouts,
        _coach_chat,
        _settings,
    ):
        app.include_router(module.router)

    @app.get("/healthz")
    def healthz():
        """For the container health check and ZimaOS: up, and whether the data folder can be written (v1)."""
        return JSONResponse({"ok": True, "data_dir_writable": platform.data_writable()})

    @app.exception_handler(NeedsLogin)
    async def needs_login(request: Request, exc: NeedsLogin):
        return go(exc.to)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> HTMLResponse:
        page = render(request, "error.html", status=exc.status_code, detail=exc.detail)
        page.status_code = exc.status_code
        return page

    @app.exception_handler(Exception)
    async def crash(request: Request, exc: Exception) -> HTMLResponse:
        """A page that failed: written to the event log (who, which page, the error), then a plain error page."""
        athlete = request.session.get("user_id") if "session" in request.scope else None
        platform.log(
            athlete, "page", "error", f"{request.method} {request.url.path}: {type(exc).__name__}: {exc}", "web"
        )
        page = render(request, "error.html", status=500, detail="Something went wrong. It is in the event log.")
        page.status_code = 500
        return page

    return app
