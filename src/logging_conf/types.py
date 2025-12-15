"""Typing for various data structures."""

from __future__ import annotations

from typing import (
    Any,
    MutableMapping,
    Sequence,
)

try:
    # Python 3.11+
    from typing import TypedDict
except ImportError:  # pragma: no cover
    from typing_extensions import TypedDict


_FormatterDict = TypedDict(
    "_FormatterDict",
    {
        "format": str,
        "datefmt": str,
        "()": str,
    },
    total=False,
)
_HandlerDict = TypedDict(
    "_HandlerDict",
    {
        "class": str,
        "level": str,
        "formatter": str,
        "stream": Any,
        "()": str,
    },
    total=False,
)


class _LoggerDict(TypedDict, total=False):
    level: str
    handlers: Sequence[str]
    propagate: bool


class _RootDict(TypedDict, total=False):
    level: str
    handlers: Sequence[str]


class DictConfig(TypedDict, total=False):
    """A dictConfig-style dict, with some optional keys and a few custom types.

    This object represents the root of the logging config, as passed to logging.config.dictConfig. It is not fully
    typed because logging's dictConfig is extensible. We only type the keys we use here.
    """

    version: int
    disable_existing_loggers: bool
    formatters: MutableMapping[str, _FormatterDict]
    handlers: MutableMapping[str, _HandlerDict]
    loggers: MutableMapping[str, _LoggerDict]
    root: _RootDict
