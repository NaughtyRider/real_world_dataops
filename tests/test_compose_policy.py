"""Policy checks on the resolved Compose file. Needs the Docker CLI, not the daemon."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from dataops.devtools.profiles import KNOWN_PROFILES

pytestmark = pytest.mark.docker

ROOT = Path(__file__).resolve().parents[1]
PINNED = re.compile(r"@sha256:[0-9a-f]{64}$")


@pytest.fixture(scope="module")
def services(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    docker = shutil.which("docker")
    if docker is None:
        pytest.skip("Docker CLI not installed")
    # A throwaway env file, so the developer's real .env (with secrets) is never read here.
    env_file = tmp_path_factory.mktemp("compose") / "policy.env"
    env_file.write_text("POSTGRES_SUPERUSER_PASSWORD=policy-test-only\n", encoding="utf-8")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("POSTGRES_", "PG_", "API_", "COMPOSE_"))
    }
    profiles = [arg for name in sorted(KNOWN_PROFILES) for arg in ("--profile", name)]
    command = [docker, "compose", "--project-directory", str(ROOT), "--env-file", str(env_file)]
    result = subprocess.run(
        [*command, *profiles, "config", "--format", "json"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    parsed: dict[str, Any] = json.loads(result.stdout)["services"]
    return parsed


def test_images_are_pinned_by_digest(services: dict[str, Any]) -> None:
    for name, service in services.items():
        if "build" in service:
            continue  # local images: base images are checked in test_supply_chain.py
        assert PINNED.search(service["image"]), f"{name}: {service['image']} is not pinned"


def test_every_service_requires_a_profile(services: dict[str, Any]) -> None:
    for name, service in services.items():
        assert service.get("profiles"), f"{name} would start without a profile"


def test_ports_are_published_on_localhost_only(services: dict[str, Any]) -> None:
    for name, service in services.items():
        for port in service.get("ports", []):
            assert port.get("host_ip") == "127.0.0.1", f"{name} publishes {port} beyond localhost"


def test_airflow_and_local_llm_live_in_separate_profiles(services: dict[str, Any]) -> None:
    for name, service in services.items():
        profiles = set(service.get("profiles", []))
        assert not {"pipelines", "llm-local"} <= profiles, name
        image = service.get("image", "")
        if "airflow" in image:
            assert profiles == {"pipelines"}, name
        if "ollama" in image:
            assert profiles == {"llm-local"}, name
