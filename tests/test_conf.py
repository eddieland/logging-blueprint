"""Unit tests for logging_conf/conf.py.

NOTE: This package is **EXPERIMENTAL** and breaking changes should be expected, even to "public" interfaces.
Contributors are welcome to make _justifiable_ breaking changes to the package as-needed (along with accompanying
changes to this test suite).
"""

from __future__ import annotations

from logging_conf.conf import (
    EnvLoggingConfig,
    LogStyle,
    build_dict_config_from_env,
    merge_env_into_dict_config,
    parse_directives,
)


def test_parse_directives_handles_defaults_and_modules() -> None:
    directives = parse_directives("debug,myapp.db=warn,myapp.api=error,INFO")

    assert directives.default_level_name == "INFO"
    assert directives.module_levels == (("myapp.db", "WARNING"), ("myapp.api", "ERROR"))


def test_env_logging_config_from_env_parses_and_defaults() -> None:
    env_cfg = EnvLoggingConfig.from_env(
        {
            "PY_LOG": " ",
            "PY_LOG_STYLE": "color",
            "PY_LOG_STREAM": "stdout",
            "PY_LOG_FMT": "%(levelname)s:%(message)s",
            "PY_LOG_DATEFMT": "%H:%M:%S",
            "PY_LOG_DISABLE_EXISTING": "1",
        }
    )

    assert env_cfg.directives == "info"
    assert env_cfg.style == LogStyle.COLOR
    assert env_cfg.stream == "stdout"
    assert env_cfg.fmt == "%(levelname)s:%(message)s"
    assert env_cfg.datefmt == "%H:%M:%S"
    assert env_cfg.disable_existing_loggers is True


def test_merge_env_into_dict_config_installs_defaults_without_mutation() -> None:
    base = {
        "handlers": {"existing": {"class": "logging.NullHandler"}},
        "root": {"handlers": ["existing"]},
        "loggers": {"preserve": {"level": "ERROR"}},
    }
    env_cfg = EnvLoggingConfig(
        directives="debug,myapp.db=warn",
        style=LogStyle.PLAIN,
        stream="stdout",
        fmt="%(message)s",
        datefmt="%H:%M:%S",
        disable_existing_loggers=True,
    )

    merged = merge_env_into_dict_config(base, env_cfg)

    assert base == {
        "handlers": {"existing": {"class": "logging.NullHandler"}},
        "root": {"handlers": ["existing"]},
        "loggers": {"preserve": {"level": "ERROR"}},
    }
    assert merged is not base
    assert merged["disable_existing_loggers"] is True
    assert merged["formatters"]["envlog"]["format"] == "%(message)s"
    assert merged["handlers"]["envlog_console"]["stream"] == "ext://sys.stdout"
    assert "envlog_console" in merged["root"]["handlers"]
    assert merged["root"]["level"] == "DEBUG"
    assert merged["loggers"]["myapp.db"]["level"] == "WARNING"
    assert merged["loggers"]["preserve"]["level"] == "ERROR"


def test_build_dict_config_from_env_respects_base_without_mutation() -> None:
    base = {"handlers": {"existing": {"class": "logging.NullHandler"}}}
    env_cfg = EnvLoggingConfig(directives="warning")

    built = build_dict_config_from_env(env_cfg, base=base)

    assert base == {"handlers": {"existing": {"class": "logging.NullHandler"}}}
    assert built["handlers"]["existing"]["class"] == "logging.NullHandler"
    assert built["root"]["level"] == "WARNING"
    assert built["version"] == 1
