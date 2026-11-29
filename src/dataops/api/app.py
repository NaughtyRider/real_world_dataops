"""API application factory. Day 1 serves liveness only."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from dataops import __version__
from dataops.logs import configure_logging
from dataops.settings import Settings


class Health(BaseModel):
    status: Literal["ok"]
    version: str


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API. Interactive docs are served only in the dev environment."""
    settings = settings or Settings()
    configure_logging(settings)
    dev = settings.app_env == "dev"
    app = FastAPI(
        title="DataOps R1",
        version=__version__,
        docs_url="/docs" if dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if dev else None,
    )

    @app.get("/healthz", tags=["ops"])
    def healthz() -> Health:
        return Health(status="ok", version=__version__)

    return app
