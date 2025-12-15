"""Provides a basic JSON formatter suitable for k8s / log shipping."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from logging_conf.formatter.utils import extract_extras


class JsonExtraFormatter(logging.Formatter):
    """JSON formatter suitable for k8s / log shipping.

    Includes extras (non-stdlib keys).
    """

    def format(self, record: logging.LogRecord) -> str:
        """Format as JSON, including extras and exc_info."""
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "path": record.pathname,
            "line": record.lineno,
            "func": record.funcName,
            "process": record.process,
            "thread": record.thread,
        }
        extras = extract_extras(record)
        if extras:
            payload["extra"] = extras

        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False)
