"""Utilities shared by various formatters."""

from __future__ import annotations

import json
import logging
from collections.abc import Set
from typing import Any, Final

_STD_RECORD_KEYS: Final[Set[str]] = {
    "name",
    "msg",
    "args",
    "levelname",
    "levelno",
    "pathname",
    "filename",
    "module",
    "exc_info",
    "exc_text",
    "stack_info",
    "lineno",
    "funcName",
    "created",
    "msecs",
    "relativeCreated",
    "thread",
    "threadName",
    "processName",
    "process",
    "message",
    "asctime",
}


def extract_extras(record: logging.LogRecord) -> dict[str, Any]:
    """Given a LogRecord, extract any non-standard attributes.

    This function takes in a LogRecord and returns a dictionary of any attributes that are not part of the standard
    LogRecord keys. It also ensures that the values are JSON serializable, and if not, converts them to a string
    representation.

    Args:
        record: The log record from which to extract non-standard attributes.

    Returns:
        A mapping of non-standard attribute names to their values, with values converted to strings if they are not
        JSON serializable.
    """
    # LogRecord is dynamic; extras appear on __dict__.
    out: dict[str, Any] = {}
    for k, v in record.__dict__.items():
        if k in _STD_RECORD_KEYS:
            continue
        # Avoid unserializable objects in a basic way
        try:
            json.dumps(v)
            out[k] = v
        except Exception:
            out[k] = repr(v)
    return out


def require_python_json_logger() -> None:
    """Ensure that the 'python-json-logger' package is installed by importing it.

    This function can be used to check whether the 'python-json-logger' package is available in the current
    environment. The goal is to provide a simple, consistent error message to users if the package is not installed.
    There is some start-up overhead to this check, but it's a relatively small price to pay, especially since this
    should only ever be called once per process.

    Raises:
        RuntimeError: If the 'python-json-logger' package is not installed.
    """
    try:
        import importlib

        importlib.import_module("pythonjsonlogger.json")
    except ImportError as exc:  # pragma: no cover - exercised in integration paths
        msg = (
            "LogStyle.JSON requires optional dependency 'python-json-logger'. "
            "Install with `pip install logging-conf[json]` or add python-json-logger to your dependencies."
        )
        raise RuntimeError(msg) from exc
