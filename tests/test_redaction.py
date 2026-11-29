import base64
import json

import pytest

from dataops.redaction import REDACTED, is_sensitive_key, redact_data, redact_text

# Built at runtime: secret scanners match these formats, so no literal sits in the repo.
FAKE_GOOGLE_KEY = "AIza" + "A" * 35


def _fake_jwt() -> str:
    def part(obj: dict[str, str]) -> str:
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()

    return f"{part({'alg': 'RS256'})}.{part({'sub': 'demo'})}.c2lnbmF0dXJl"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("postgresql://etl:s3cr3t@db:5432/wh", f"postgresql://etl:{REDACTED}@db:5432/wh"),
        ("Authorization: Bearer abc.def-123", f"Authorization: Bearer {REDACTED}"),
        ("password=hunter2 host=db", f"password={REDACTED} host=db"),
        ("API_KEY: 'abc123'", f"API_KEY: {REDACTED}"),
        (f"key={FAKE_GOOGLE_KEY}", "key=[REDACTED_API_KEY]"),
    ],
)
def test_masks_credentials_in_text(raw: str, expected: str) -> None:
    assert redact_text(raw) == expected


def test_masks_json_web_tokens() -> None:
    assert redact_text(f"payload {_fake_jwt()} end") == "payload [REDACTED_JWT] end"


@pytest.mark.parametrize(
    "text",
    [
        'ERROR: column "amount" does not exist',
        "tokens used: 1234",
        "https://example.com/path?q=1",
    ],
)
def test_leaves_ordinary_text_alone(text: str) -> None:
    assert redact_text(text) == text


@pytest.mark.parametrize(
    ("key", "sensitive"),
    [
        ("password", True),
        ("db_password", True),
        ("apiKey", True),
        ("x-api-key", True),
        ("Authorization", True),
        ("access_token", True),
        ("dsn", True),
        ("input_tokens", False),
        ("table_name", False),
        ("monkey", False),
    ],
)
def test_detects_sensitive_keys(key: str, sensitive: bool) -> None:
    assert is_sensitive_key(key) is sensitive


def test_masks_nested_structures() -> None:
    data = {
        "db_password": "x",
        "input_tokens": 12,
        "nested": {"apiKey": "y", "note": "postgresql://u:p@h/db"},
        "items": ["Bearer t0k3n", 5],
    }
    assert redact_data(data) == {
        "db_password": REDACTED,
        "input_tokens": 12,
        "nested": {"apiKey": REDACTED, "note": f"postgresql://u:{REDACTED}@h/db"},
        "items": [f"Bearer {REDACTED}", 5],
    }
