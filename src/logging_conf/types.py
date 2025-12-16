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


def ensure_mutable_mapping(d: dict[str, Any], key: str) -> MutableMapping[str, Any]:
    """Given a dict `d`, ensure it has a mutable mapping at key `key`.

    Args:
        d: A dict to modify in place.
        key: A key in `d` that should be a dict or mapping.
            If not, we create one.
            If it's not a dict, we copy to a new dict.

    Returns:
        The dict or mapping at `d[key]`, which is guaranteed to be mutable.
    """
    v = d.get(key)
    if v is None:
        m: dict[str, Any] = {}
        d[key] = m
        return m
    if isinstance(v, dict):
        m2 = dict(v)
        d[key] = m2
        return m2

    # If user passed a non-dict mapping, copy to dict.
    m2 = dict(v)
    d[key] = m2
    return m2
