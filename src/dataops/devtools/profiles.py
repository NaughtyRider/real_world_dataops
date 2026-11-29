"""Docker Compose profile rules for a 16 GB laptop (ADR-0001)."""

from collections.abc import Iterable
from typing import Final

KNOWN_PROFILES: Final = frozenset({"core", "dev", "pipelines", "llm-local"})
# Airflow needs 2.5-3.5 GB and a local LLM 2-3 GB more: together they starve the laptop.
EXCLUSIVE_GROUPS: Final = (frozenset({"pipelines", "llm-local"}),)


class ProfileError(ValueError):
    """The requested profile combination is not allowed."""


def validate_profiles(requested: Iterable[str], running: Iterable[str] = ()) -> tuple[str, ...]:
    """Return the requested profiles, deduplicated in order, or raise ProfileError.

    ``running`` holds the profiles of services already up, so the rule also holds
    across separate ``up`` calls.
    """
    ordered = tuple(dict.fromkeys(p.strip() for p in requested if p.strip()))
    if not ordered:
        raise ProfileError("name at least one profile, for example: core")
    unknown = sorted(set(ordered) - KNOWN_PROFILES)
    if unknown:
        known = ", ".join(sorted(KNOWN_PROFILES))
        raise ProfileError(f"unknown profile(s): {', '.join(unknown)} (known: {known})")
    active = set(ordered) | set(running)
    for group in EXCLUSIVE_GROUPS:
        if group <= active:
            names = " and ".join(sorted(group))
            raise ProfileError(f"{names} must not run at the same time; stop one first")
    return ordered
