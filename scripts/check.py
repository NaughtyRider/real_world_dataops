"""Run the checks CI runs: lint, format, types and unit tests.

python scripts/check.py           # offline checks
python scripts/check.py --audit   # plus a vulnerability audit of requirements/dev.txt
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
UNIT_TESTS = "not stack and not airflow and not live_llm"

STEPS: list[tuple[str, list[str]]] = [
    ("ruff lint", [PY, "-m", "ruff", "check", "."]),
    ("ruff format", [PY, "-m", "ruff", "format", "--check", "."]),
    ("mypy", [PY, "-m", "mypy"]),
    ("pytest", [PY, "-m", "pytest", "-m", UNIT_TESTS]),
]
AUDIT: tuple[str, list[str]] = (
    "pip-audit",
    [
        PY,
        "-m",
        "pip_audit",
        "--requirement",
        "requirements/dev.txt",
        "--require-hashes",
        "--disable-pip",
        "--progress-spinner",
        "off",
    ],
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--audit", action="store_true", help="also audit dependencies (network)")
    args = parser.parse_args(argv)

    steps = [*STEPS, AUDIT] if args.audit else STEPS
    failed = []
    for name, command in steps:
        print(f"\n== {name}", flush=True)
        if subprocess.run(command, cwd=ROOT, check=False).returncode != 0:
            failed.append(name)
    summary = "all checks passed" if not failed else "FAILED: " + ", ".join(failed)
    print(f"\n== summary: {summary}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
