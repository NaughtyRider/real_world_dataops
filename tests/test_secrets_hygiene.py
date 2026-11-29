import shutil
import subprocess
from pathlib import Path

import pytest

from dataops.redaction import is_sensitive_key

ROOT = Path(__file__).resolve().parents[1]


def test_env_example_holds_no_secret_values() -> None:
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not key.lstrip().startswith("#") and is_sensitive_key(key):
            assert value == "__GENERATE__", f"{key} must be generated, not committed"


@pytest.mark.parametrize("path", [".env", ".secrets/dev_jwt_private.pem", "key.json"])
def test_secret_paths_are_git_ignored(path: str) -> None:
    git = shutil.which("git")
    if git is None or not (ROOT / ".git").exists():
        pytest.skip("not a git checkout")
    result = subprocess.run([git, "check-ignore", "--quiet", path], cwd=ROOT, check=False)
    assert result.returncode == 0, f"{path} is not git-ignored"
