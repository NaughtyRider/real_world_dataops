import io
import json

import structlog

from dataops.logs import configure_logging
from dataops.redaction import REDACTED
from dataops.settings import Settings


def test_rendered_logs_contain_no_secrets() -> None:
    stream = io.StringIO()
    configure_logging(Settings(app_env="test"), stream=stream)
    structlog.get_logger().info(
        "connecting to postgresql://etl:hunter2@db/wh",
        password="hunter2",
        input_tokens=5,
    )
    output = stream.getvalue()
    assert "hunter2" not in output
    record = json.loads(output.strip().splitlines()[-1])
    assert record["password"] == REDACTED
    assert record["input_tokens"] == 5
    assert record["service"] == "dataops"
    assert record["level"] == "info"


def test_filters_below_configured_level() -> None:
    stream = io.StringIO()
    configure_logging(Settings(app_env="test", log_level="WARNING"), stream=stream)
    structlog.get_logger().info("hidden")
    structlog.get_logger().warning("shown")
    events = [json.loads(line)["event"] for line in stream.getvalue().splitlines()]
    assert events == ["shown"]
