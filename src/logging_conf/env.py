"""Environment variable processing.

This module provides a set of well-known environment variable keys and functions to process them.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from enum import Enum
from typing import Final, overload

DEFAULT_ENV_PREFIX: Final = "PY_LOG_"


class Env(str, Enum):
    """Well-known environment variable keys."""

    #: The ``PY_LOG`` environment variable, which contains directives to influence log levels.
    #: Example values: ``PY_LOG=INFO,myapp=DEBUG``, ``PY_LOG=ERROR,myapp=WARNING,sqlalchemy.engine=INFO``.
    PY_LOG = "PY_LOG"
    #: The ``PY_LOG_FMT`` environment variable, which overrides the formatting of log messages.
    #: This is used in different ways depending on the formatter in use (``PY_LOG_STYLE``).
    PY_LOG_FMT = "PY_LOG_FMT"
    #: The ``PY_LOG_DATEFMT`` environment variable, which specifies the date format to use for log messages.
    #: Example values: ``PY_LOG_DATEFMT=%Y-%m-%d %H:%M:%S``.
    PY_LOG_DATEFMT = "PY_LOG_DATEFMT"
    #: The ``PY_LOG_STREAM`` environment variable, which specifies the stream to use for log messages.
    #: Example values: ``PY_LOG_STREAM=stderr`` (default), ``PY_LOG_STREAM=stdout``.
    PY_LOG_STREAM = "PY_LOG_STREAM"
    #: The ``PY_LOG_STYLE`` environment variable, which specifies the style to use for log messages.
    #: Example values: ``PY_LOG_STYLE=auto`` (default), ``PY_LOG_STYLE=pretty``, ``PY_LOG_STYLE=json``.
    PY_LOG_STYLE = "PY_LOG_STYLE"
    #: The ``PY_LOG_DISABLE_EXISTING`` environment variable, which disables existing loggers.
    #: This ensures that only the specific loggers we configure are active.
    PY_LOG_DISABLE_EXISTING = "PY_LOG_DISABLE_EXISTING"

    def key(self, *, prefix: str = DEFAULT_ENV_PREFIX) -> str:
        """Resolve the environment variable name for a custom prefix."""
        base = prefix.rstrip("_")
        if not base:
            raise ValueError("Env var prefix must include at least one non-underscore character.")
        if self is Env.PY_LOG:
            return base
        suffix = self.value.removeprefix("PY_LOG_")
        return f"{base}_{suffix}"

    @overload
    def get(
        self,
        default: str,
        /,
        env: Mapping[str, str] | None = None,
        *,
        prefix: str = DEFAULT_ENV_PREFIX,
    ) -> str: ...

    @overload
    def get(
        self,
        default: str | None = None,
        /,
        env: Mapping[str, str] | None = None,
        *,
        prefix: str = DEFAULT_ENV_PREFIX,
    ) -> str | None: ...

    def get(
        self,
        default: str | None = None,
        /,
        env: Mapping[str, str] | None = None,
        *,
        prefix: str = DEFAULT_ENV_PREFIX,
    ) -> str | None:
        """Retrieve the value of the environment variable.

        Args:
            default: Default value to return if the environment variable is not set.
            env: Environment variables mapping to use instead of `os.environ`. This is useful for testing.
            prefix: Prefix for environment variable names. Defaults to `PY_LOG_`.

        Returns:
            The value of the environment variable, or the default value if it is not set.
        """
        key = self.key(prefix=prefix)
        if env is not None:
            return env.get(key, default)

        return os.environ.get(key, default)


def parse_bool(s: str) -> bool:
    """Parse a string as a boolean value.

    It's assumed that this string was sourced from an environment variable, so it's trimmed and lowercased before
    parsing.

    Examples:
        >>> parse_bool("1")
        True
        >>> parse_bool("true")
        True
        >>> parse_bool("false")
        False
    """
    return s.strip().lower() in {"1", "true", "yes", "y", "on"}
