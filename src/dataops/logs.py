"""Structured JSON logging. Every event is redacted before it is rendered."""

import logging
import sys
from typing import TextIO

import structlog
from structlog.typing import EventDict, Processor, WrappedLogger

from dataops.redaction import redact_data
from dataops.settings import Settings


def redact_event(_logger: WrappedLogger, _method: str, event_dict: EventDict) -> EventDict:
    """structlog processor: mask secrets in keys and string values."""
    return {key: redact_data(value, key=key) for key, value in event_dict.items()}


def configure_logging(settings: Settings, stream: TextIO | None = None) -> None:
    """Configure structlog for this process; output goes to ``stream`` or stdout."""

    def add_service(_logger: WrappedLogger, _method: str, event_dict: EventDict) -> EventDict:
        event_dict.setdefault("service", settings.service_name)
        return event_dict

    renderer: Processor = (
        structlog.processors.JSONRenderer()
        if settings.log_format == "json"
        else structlog.dev.ConsoleRenderer(colors=False)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            add_service,
            structlog.processors.format_exc_info,
            redact_event,  # last before rendering: nothing reaches output unmasked
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[settings.log_level]
        ),
        logger_factory=structlog.PrintLoggerFactory(file=stream or sys.stdout),
        cache_logger_on_first_use=False,
    )
