"""Core logging configuration utilities."""

from __future__ import annotations

import logging
import logging.config
import os
from dataclasses import dataclass
from typing import (
    Any,
    Dict,
    Final,
    Mapping,
    MutableMapping,
    Sequence,
    cast,
)

from logging_conf.directives import parse_directives
from logging_conf.formatter.pretty import PrettyFormatter
from logging_conf.styles import LogStyle, parse_style, resolve_style

try:
    from typing import Self
except ImportError:  # pragma: no cover
    from typing_extensions import Self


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
        style = parse_style(style_raw)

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

    style = resolve_style(env.style)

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
        m2 = dict(v)
        d[key] = m2
        return m2
    # If user passed a non-dict mapping, copy to dict.
    m2 = dict(cast(Mapping[str, Any], v))
    d[key] = m2
    return m2


def _parse_bool(s: str) -> bool:
    return s.strip().lower() in {"1", "true", "yes", "y", "on"}


def _make_formatter_dict(env: EnvLoggingConfig, style: LogStyle) -> dict[str, Any]:
    match style:
        case LogStyle.JSON:
            _require_python_json_logger()
            return {
                "()": "pythonjsonlogger.json.JsonFormatter",
                "format": "%(levelname)s %(name)s %(message)s %(asctime)s",
            }
        case LogStyle.PRETTY:
            return {
                "()": f"{PrettyFormatter.__module__}.{PrettyFormatter.__qualname__}",
                "format": env.fmt,
                "datefmt": env.datefmt,
            }
        case _:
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


def _require_python_json_logger() -> None:
    try:
        import importlib

        importlib.import_module("pythonjsonlogger.json")
    except ImportError as exc:  # pragma: no cover - exercised in integration paths
        raise RuntimeError(
            "LogStyle.JSON requires optional dependency 'python-json-logger'. "
            "Install with `pip install logging-conf[json]` or add python-json-logger to your dependencies."
        ) from exc
