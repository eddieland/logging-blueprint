"""python-json-logger backed formatter."""

from __future__ import annotations

from pythonjsonlogger.json import JsonFormatter


class PythonJsonLoggerFormatter(JsonFormatter):
    """Thin wrapper around python-json-logger's JsonFormatter."""

    def __init__(self) -> None:
        """Initialize the formatter with compact UTF-8 JSON output."""
        super().__init__(
            "%(levelname)s %(name)s %(message)s %(asctime)s",
            json_indent=None,
            json_ensure_ascii=False,
        )
