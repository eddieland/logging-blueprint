"""Core logging configuration utilities."""

from __future__ import annotations

import logging
import logging.config
import os
import sys
from dataclasses import dataclass
from enum import Enum
from typing import (
    Any,
    Dict,
    Final,
    Mapping,
    MutableMapping,
    Optional,
    Sequence,
    Tuple,
    cast,
)

try:
    # Python 3.11+
    from typing import TypedDict
except ImportError:  # pragma: no cover
    from typing_extensions import TypedDict

try:
    from typing import Self
except ImportError:  # pragma: no cover
    from typing_extensions import Self


# -----------------------------
# Public types
# -----------------------------


class LogStyle(str, Enum):
    """Enumeration of logging styles supported by this module."""

    #: Plain text, no colors or JSON.
    PLAIN = "plain"
    #: Colored output, for human-friendly console output.
    COLOR = "color"
    #: Structured JSON output, for machine-friendly logging.
    JSON = "json"
    #: Automatically choose style based on environment.
    AUTO = "auto"


@dataclass(frozen=True)
class EnvLoggingConfig:
    """Rust-inspired env-driven logging configuration.

    Main knobs:
      - directives: Rust-like filter string (module=level, default level, comma-separated)
      - style: plain|color|json|auto
      - stream: stdout|stderr (for the console handler)
      - fmt/datefmt: for plain/color formatting
      - disable_existing_loggers: logging.dictConfig flag
    """

    directives: str
    style: LogStyle = LogStyle.AUTO
    stream: str = "stderr"
    fmt: str = "%(asctime)s %(levelname)s %(name)s: %(message)s"
    datefmt: str = "%Y-%m-%d %H:%M:%S"
    disable_existing_loggers: bool = False

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Self:
        """Create an EnvLoggingConfig from environment variables.

        This reads from os.environ by default, but you can also pass in a custom mapping.

        Args:
            environ: Optional custom mapping of env vars to values. If None, we use os.environ.

        Returns:
            An EnvLoggingConfig object, populated with values from the environment.
        """
        env = os.environ if environ is None else environ

        directives = env.get("PY_LOG", "").strip()
        if not directives:
            # Reasonable default: INFO (like many Rust env_logger examples)
            directives = "info"

        style_raw = env.get("PY_LOG_STYLE", "auto").strip().lower()
        style = _parse_style(style_raw)

        stream = env.get("PY_LOG_STREAM", "stderr").strip().lower()
        if stream not in ("stderr", "stdout"):
            stream = "stderr"

        fmt = env.get("PY_LOG_FMT", "%(asctime)s %(levelname)s %(name)s: %(message)s")
        datefmt = env.get("PY_LOG_DATEFMT", "%Y-%m-%d %H:%M:%S")

        disable_existing = _parse_bool(env.get("PY_LOG_DISABLE_EXISTING", "0"))

        return cls(
            directives=directives,
            style=style,
            stream=stream,
            fmt=fmt,
            datefmt=datefmt,
            disable_existing_loggers=disable_existing,
        )


# -----------------------------
# Typed dictConfig helpers
# -----------------------------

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


# -----------------------------
# Public API
# -----------------------------


def build_dict_config_from_env(
    env: EnvLoggingConfig | None = None,
    *,
    base: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    """Create a new dictConfig dict from env (optionally merging into a base config).

    - If base is provided, we copy it and overlay env choices.
    - Return type is Dict[str, Any] because logging's dictConfig schema is extensible.
    """
    if env is None:
        env = EnvLoggingConfig.from_env()

    base_cfg: dict[str, Any] = dict(base) if base is not None else {}
    merged = merge_env_into_dict_config(base_cfg, env)
    return merged


def merge_env_into_dict_config(
    config: Mapping[str, Any],
    env: EnvLoggingConfig | None = None,
) -> dict[str, Any]:
    """Merge env logging settings into an existing dictConfig-style mapping.

    This is the main "jumping off point" for:
      - YAML-derived dicts
      - arbitrary dict configs
      - programmatically built configs

    We return a new dict and do not mutate `config`.
    """
    if env is None:
        env = EnvLoggingConfig.from_env()

    style = _resolve_style(env.style)

    # Start with a deep-ish copy for the top-level keys we touch.
    out: Dict[str, Any] = dict(config)

    # Ensure baseline dictConfig structure exists.
    out.setdefault("version", 1)
    out["disable_existing_loggers"] = bool(env.disable_existing_loggers)

    formatters = _ensure_mutable_mapping(out, "formatters")
    handlers = _ensure_mutable_mapping(out, "handlers")
    loggers = _ensure_mutable_mapping(out, "loggers")
    root = _ensure_mutable_mapping(out, "root")

    # Install a default console handler + formatter, unless user already has something.
    # We use stable names so users can reference/override them in YAML.
    formatter_name: Final[str] = "envlog"
    handler_name: Final[str] = "envlog_console"

    if formatter_name not in formatters:
        formatters[formatter_name] = _make_formatter_dict(env, style)

    if handler_name not in handlers:
        handlers[handler_name] = _make_console_handler_dict(env, style, formatter_name)

    # Root logger: set level from directives default, install handler if none.
    directives = parse_directives(env.directives)
    default_level = directives.default_level_name or "INFO"

    root.setdefault("level", default_level)
    root_handlers = list(cast(Sequence[str], root.get("handlers", [])))
    if handler_name not in root_handlers:
        root_handlers.append(handler_name)
    root["handlers"] = root_handlers

    # Per-logger levels from directives
    for logger_name, level_name in directives.module_levels:
        entry = dict(cast(Mapping[str, Any], loggers.get(logger_name, {})))
        entry["level"] = level_name
        # By default, don't force handlers; allow user config to decide.
        loggers[logger_name] = cast(Any, entry)

    return out


def apply_env_logging(
    env: EnvLoggingConfig | None = None,
    *,
    base: Mapping[str, Any] | None = None,
) -> None:
    """One-liner: merge env config into base (if any) and call logging.config.dictConfig."""
    cfg = build_dict_config_from_env(env, base=base)
    logging.config.dictConfig(cfg)


# -----------------------------
# Rust-like directive parsing
# -----------------------------


@dataclass(frozen=True, slots=True)
class ParsedDirectives:
    """Parsed form of Rust-like directives.

    - default_level_name: e.g. "INFO"
    - module_levels: list of ("pkg.sub", "DEBUG")
    """

    default_level_name: Optional[str]
    module_levels: Tuple[Tuple[str, str], ...]


def parse_directives(directives: str) -> ParsedDirectives:
    """Parse "info,myapp.db=debug,urllib3=warning" like env_logger.

    Rules:
      - Comma-separated directives
      - Each directive is either:
          level
          module=level
      - First bare "level" becomes the default root level (last bare wins)
    """
    default_level: Optional[str] = None
    module_levels: list[tuple[str, str]] = []

    for raw in directives.split(","):
        item = raw.strip()
        if not item:
            continue

        if "=" in item:
            mod, lvl = item.split("=", 1)
            mod = mod.strip()
            lvl_name = _normalize_level_name(lvl.strip())
            if mod:
                module_levels.append((mod, lvl_name))
        else:
            default_level = _normalize_level_name(item)

    return ParsedDirectives(default_level_name=default_level, module_levels=tuple(module_levels))


def _ensure_mutable_mapping(d: dict[str, Any], key: str) -> MutableMapping[str, Any]:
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
        return v
    # If user passed a non-dict mapping, copy to dict.
    m2 = dict(cast(Mapping[str, Any], v))
    d[key] = m2
    return m2


def _parse_bool(s: str) -> bool:
    return s.strip().lower() in {"1", "true", "yes", "y", "on"}


def _parse_style(s: str) -> LogStyle:
    try:
        return LogStyle(s)
    except ValueError:
        return LogStyle.AUTO


def _resolve_style(style: LogStyle) -> LogStyle:
    if style != LogStyle.AUTO:
        return style

    # AUTO heuristic: prefer JSON when running in k8s or when stdout is not a TTY.
    if "KUBERNETES_SERVICE_HOST" in os.environ:
        return LogStyle.JSON
    if not sys.stderr.isatty() and not sys.stdout.isatty():
        return LogStyle.JSON
    return LogStyle.COLOR


def _normalize_level_name(raw: str) -> str:
    x = raw.strip().upper()
    aliases: dict[str, str] = {
        "WARN": "WARNING",
        "ERR": "ERROR",
        "CRIT": "CRITICAL",
        "FATAL": "CRITICAL",
        "TRACE": "DEBUG",  # stdlib doesn't have TRACE by default
    }
    x = aliases.get(x, x)
    # Validate, fall back to INFO
    if logging.getLevelName(x) == f"Level {x}":  # unknown string
        return "INFO"
    return x


def _make_formatter_dict(env: EnvLoggingConfig, style: LogStyle) -> dict[str, Any]:
    if style == LogStyle.JSON:
        return {"()": f"{__name__}.JsonExtraFormatter"}
    if style == LogStyle.COLOR:
        return {"()": f"{__name__}.ColorExtraFormatter", "format": env.fmt, "datefmt": env.datefmt}
    return {"format": env.fmt, "datefmt": env.datefmt}


def _make_console_handler_dict(env: EnvLoggingConfig, style: LogStyle, formatter_name: str) -> dict[str, Any]:
    stream_ref = "ext://sys.stdout" if env.stream == "stdout" else "ext://sys.stderr"
    base: Dict[str, Any] = {
        "class": "logging.StreamHandler",
        "level": "NOTSET",
        "formatter": formatter_name,
        "stream": stream_ref,
    }
    return base
