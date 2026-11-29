"""Every external build input is pinned to immutable content (ADR-0011)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")
ACTION_SHA = re.compile(r"^\s*-?\s*uses:\s*[\w.-]+/[\w.-]+@[0-9a-f]{40}(\s|$)")


def test_dockerfile_base_images_are_pinned_by_digest() -> None:
    dockerfiles = sorted((ROOT / "docker").glob("*.Dockerfile"))
    assert dockerfiles, "no Dockerfiles found"
    for path in dockerfiles:
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if parts and parts[0].upper() == "FROM":
                assert IMAGE_DIGEST.search(parts[1]), f"{path.name}: {parts[1]} is not pinned"


def test_github_actions_are_pinned_to_commits() -> None:
    workflows = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
    assert workflows, "no workflows found"
    for path in workflows:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "uses:" in line:
                assert ACTION_SHA.match(line), f"{path.name}: not pinned to a commit: {line}"


def test_requirements_are_fully_hashed() -> None:
    for name in ("app.txt", "dev.txt"):
        text = (ROOT / "requirements" / name).read_text(encoding="utf-8")
        pins = re.findall(r"^[A-Za-z0-9][\w.-]*==\S+", text, flags=re.MULTILINE)
        assert pins, f"{name} has no pinned requirements"
        assert text.count("--hash=sha256:") >= len(pins), f"{name} has unhashed requirements"
