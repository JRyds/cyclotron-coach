"""web: pages and forms. Displays only; no figures or coaching logic. The only module that imports FastAPI
(D3 section 1.1). Run with `uvicorn --factory cyclotron.web.api:create_app`, one worker (D3 section 8)."""

from cyclotron.web._app import create_app

__all__ = ["create_app"]
