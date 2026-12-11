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
from cyclotron.web import _activity, _auth, _coach_chat, _history, _home, _numbers, _profile, _rider, _settings, _setup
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
    for module in (_auth, _setup, _profile, _home, _history, _numbers, _rider, _activity, _coach_chat, _settings):
        app.include_router(module.router)

    @app.get("/healthz")
    def healthz():
        """For the container health check and ZimaOS: up, and whether the data folder can be written (v1)."""
        try:
            probe = platform.data_path() / ".write-check"
            probe.write_text("ok")
            probe.unlink()
            writable = True
        except OSError:
            writable = False
        return JSONResponse({"ok": True, "data_dir_writable": writable})

    @app.exception_handler(NeedsLogin)
    async def needs_login(request: Request, exc: NeedsLogin):
        return go(exc.to)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> HTMLResponse:
        page = render(request, "error.html", status=exc.status_code, detail=exc.detail)
        page.status_code = exc.status_code
        return page

    return app
