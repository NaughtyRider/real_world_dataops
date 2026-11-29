import pytest

from dataops.devtools.profiles import ProfileError, validate_profiles


def test_airflow_and_local_llm_cannot_start_together() -> None:
    with pytest.raises(ProfileError, match="must not run at the same time"):
        validate_profiles(["core", "pipelines", "llm-local"])


def test_rule_holds_across_separate_up_calls() -> None:
    with pytest.raises(ProfileError, match="must not run at the same time"):
        validate_profiles(["llm-local"], running=["core", "pipelines"])


def test_unknown_profile_is_rejected() -> None:
    with pytest.raises(ProfileError, match="unknown profile"):
        validate_profiles(["core", "kafka"])


def test_empty_request_is_rejected() -> None:
    with pytest.raises(ProfileError, match="at least one profile"):
        validate_profiles([" "])


def test_valid_request_is_deduplicated_in_order() -> None:
    assert validate_profiles(["core", "pipelines", "core"], running=["core"]) == (
        "core",
        "pipelines",
    )
