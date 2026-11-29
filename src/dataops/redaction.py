"""Deterministic masking of secrets in text and structured data.

Used before anything is logged and, from Day 5, before evidence is stored
(ADR-0010). The trade-off favours masking: a false positive hides a harmless
value, a false negative leaks a credential.
"""

import itertools
import re
from collections.abc import Mapping
from typing import Any, Final

REDACTED: Final = "[REDACTED]"

# Mapping keys are split into words, so "input_tokens" stays visible while
# "access_token", "db_password" and "apiKey" are masked.
_SENSITIVE_WORDS: Final = frozenset(
    {
        "apikey",
        "authorization",
        "cookie",
        "credential",
        "credentials",
        "dsn",
        "passwd",
        "password",
        "pwd",
        "secret",
        "token",
    }
)
_SENSITIVE_PAIRS: Final = frozenset(
    {("access", "key"), ("api", "key"), ("private", "key"), ("secret", "key")}
)
_CAMEL_BOUNDARY: Final = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_NON_ALNUM: Final = re.compile(r"[^a-z0-9]+")

_TEXT_RULES: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    # scheme://user:password@host
    (re.compile(r"(\b[a-zA-Z][a-zA-Z0-9+.-]*://[^\s:/@]+:)[^\s@/]+@"), rf"\g<1>{REDACTED}@"),
    # Authorization: Bearer <token>
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9\-._~+/]+=*"), f"Bearer {REDACTED}"),
    # JSON Web Tokens: three base64url segments; the header starts with '{"'
    (re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+"), "[REDACTED_JWT]"),
    # Google API keys, the format Gemini keys use
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_API_KEY]"),
    # key=value or key: value, where the key names a secret
    (
        re.compile(
            r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|access[_-]?token|token)"
            r"(\s*[=:]\s*)(['\"]?)[^\s'\",;&]+\3"
        ),
        rf"\g<1>\g<2>{REDACTED}",
    ),
)


def is_sensitive_key(key: str) -> bool:
    """Return True when a mapping key names a secret."""
    words = [w for w in _NON_ALNUM.split(_CAMEL_BOUNDARY.sub("_", key).lower()) if w]
    if any(word in _SENSITIVE_WORDS for word in words):
        return True
    return any(pair in _SENSITIVE_PAIRS for pair in itertools.pairwise(words))


def redact_text(text: str) -> str:
    """Mask credentials embedded in free text."""
    for pattern, replacement in _TEXT_RULES:
        text = pattern.sub(replacement, text)
    return text


def redact_data(value: Any, *, key: str | None = None) -> Any:
    """Mask secrets in nested mappings, lists, tuples and strings."""
    if key is not None and is_sensitive_key(key):
        return REDACTED
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, Mapping):
        return {k: redact_data(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_data(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_data(item) for item in value)
    return value
