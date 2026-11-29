"""Start and stop Compose profiles with the laptop's resource rules enforced.

Run with the project's Python, from any directory:
    python scripts/stack.py up core --build    # platform database and API
    python scripts/stack.py up core pipelines  # plus Airflow (from Day 3)
    python scripts/stack.py ps
    python scripts/stack.py down               # stops containers, keeps data volumes
"""

import argparse
import json
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dataops.devtools.profiles import (  # noqa: E402
    KNOWN_PROFILES,
    ProfileError,
    validate_profiles,
)

ENV_FILE = ROOT / ".env"
ENV_EXAMPLE = ROOT / ".env.example"
GENERATE = "__GENERATE__"
ALL_PROFILES = [arg for name in sorted(KNOWN_PROFILES) for arg in ("--profile", name)]


def ensure_env_file() -> None:
    """Create .env from .env.example, replacing __GENERATE__ with random secrets."""
    if ENV_FILE.exists():
        return
    lines = []
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.lstrip().startswith("#") and value.strip() == GENERATE:
            lines.append(f"{key}={secrets.token_urlsafe(24)}")
        else:
            lines.append(line)
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"created {ENV_FILE.name} with generated secrets (git-ignored)")


def compose(*args: str, capture: bool = False) -> subprocess.CompletedProcess[str]:
    docker = shutil.which("docker")
    if docker is None:
        sys.exit("docker CLI not found; install Docker Desktop")
    return subprocess.run(
        [docker, "compose", "--project-directory", str(ROOT), *args],
        check=False,
        text=True,
        capture_output=capture,
    )


def running_profiles() -> set[str]:
    """Profiles of the services that are running now."""
    config = compose(*ALL_PROFILES, "config", "--format", "json", capture=True)
    if config.returncode != 0:
        sys.exit(config.stderr.strip())
    services = json.loads(config.stdout).get("services", {})
    ps = compose(*ALL_PROFILES, "ps", "--status", "running", "--format", "json", capture=True)
    if ps.returncode != 0:
        sys.exit(ps.stderr.strip() or "docker compose ps failed; is Docker Desktop running?")
    text = ps.stdout.strip()
    if not text:
        return set()
    if text.startswith("["):
        rows = json.loads(text)
    else:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return {p for row in rows for p in services.get(row["Service"], {}).get("profiles", [])}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    up = commands.add_parser("up", help="start profiles and wait until healthy")
    up.add_argument("profiles", nargs="+", choices=sorted(KNOWN_PROFILES))
    up.add_argument("--build", action="store_true", help="rebuild local images first")
    commands.add_parser("ps", help="list services")
    commands.add_parser("down", help="stop all services; data volumes are kept")
    args = parser.parse_args(argv)

    ensure_env_file()
    if args.command == "up":
        try:
            profiles = validate_profiles(args.profiles, running=running_profiles())
        except ProfileError as exc:
            print(f"refused: {exc}", file=sys.stderr)
            return 2
        selected = [arg for name in profiles for arg in ("--profile", name)]
        extra = ["--build"] if args.build else []
        return compose(*selected, "up", "--detach", "--wait", *extra).returncode
    if args.command == "ps":
        return compose(*ALL_PROFILES, "ps").returncode
    return compose(*ALL_PROFILES, "down").returncode


if __name__ == "__main__":
    sys.exit(main())
