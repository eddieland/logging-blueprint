"""Human-friendly formatter with level colors and appended extras.

Use ``PrettyFormatter`` when logs are primarily read by people on a TTY:
- it colors messages by level when stderr/stdout is a TTY, and leaves output untouched otherwise
- it appends any non-standard `extra` fields as ``key=value`` pairs so contextual data stays visible

Example dictConfig entry:

```
{
    "formatters": {
        "pretty": {
            "format": "%(asctime)s %(levelname)s %(name)s: %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
            "()": "logging_conf.formatter.pretty.PrettyFormatter",
        }
    }
}
```

This is aimed at human-friendly displays; use a structured formatter instead when machine parsing is required.
"""

from __future__ import annotations

import logging
import logging.config
import sys

from logging_conf.formatter.utils import extract_extras


class PrettyFormatter(logging.Formatter):
    """Colorizes human-readable logs and preserves contextual extras."""

    def __init__(self, fmt: str, datefmt: str) -> None:
        """Initialize an instance of `PrettyFormatter`."""
        super().__init__(fmt=fmt, datefmt=datefmt)

    def format(self, record: logging.LogRecord) -> str:
        """Format a log record.

        This function delegates to the superclass, then appends extras. It also applies colorization.
        """
        s = super().format(record)
        extras = extract_extras(record)
        if extras:
            s = f"{s} " + " ".join(f"{k}={v}" for k, v in extras.items())
        return _colorize(record.levelno, s)


def _colorize(levelno: int, s: str) -> str:
    # ANSI; keep minimal
    if not (sys.stderr.isatty() or sys.stdout.isatty()):
        return s
    if levelno >= logging.ERROR:
        code = "31"  # red
    elif levelno >= logging.WARNING:
        code = "33"  # yellow
    elif levelno >= logging.INFO:
        code = "32"  # green
    else:
        code = "36"  # cyan
    return f"\x1b[{code}m{s}\x1b[0m"
