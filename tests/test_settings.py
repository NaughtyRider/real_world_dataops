import pytest
from pydantic import ValidationError

from dataops.settings import Settings


def test_defaults_to_dev() -> None:
    assert Settings().app_env == "dev"


def test_reads_prefixed_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATAOPS_LOG_LEVEL", "DEBUG")
    assert Settings().log_level == "DEBUG"


@pytest.mark.parametrize("env", ["prod", "production", "staging"])
def test_has_no_production_mode(monkeypatch: pytest.MonkeyPatch, env: str) -> None:
    monkeypatch.setenv("DATAOPS_APP_ENV", env)
    with pytest.raises(ValidationError):
        Settings()
