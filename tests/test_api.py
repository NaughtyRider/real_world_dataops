from fastapi.testclient import TestClient

from dataops import __version__
from dataops.api.app import create_app
from dataops.settings import Settings


def test_healthz_reports_ok_and_version() -> None:
    client = TestClient(create_app(Settings(app_env="test")))
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_interactive_docs_only_in_dev() -> None:
    assert TestClient(create_app(Settings(app_env="test"))).get("/docs").status_code == 404
    assert TestClient(create_app(Settings(app_env="dev"))).get("/docs").status_code == 200
