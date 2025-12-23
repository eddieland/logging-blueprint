"""Unit tests for logging_conf/env.py."""

from __future__ import annotations

import os
from unittest import mock

import pytest

from logging_conf.conf import build_dict_config_from_env, merge_env_into_dict_config
from logging_conf.env import Env


def test_env_key_normalizes_prefix_and_suffix() -> None:
    assert Env.PY_LOG.key(prefix="MY_APP_") == "MY_APP"
    assert Env.PY_LOG.key(prefix="MY_APP__") == "MY_APP"
    assert Env.PY_LOG_STYLE.key(prefix="MY_APP_") == "MY_APP_STYLE"
    assert Env.PY_LOG_STYLE.key(prefix="MY_APP") == "MY_APP_STYLE"


def test_env_key_rejects_blank_prefix() -> None:
    with pytest.raises(ValueError):
        Env.PY_LOG.key(prefix="__")


def test_env_get_uses_prefix_with_mapping() -> None:
    env = {"MY_APP": "info", "MY_APP_STYLE": "plain"}

    assert Env.PY_LOG.get("", env, prefix="MY_APP_") == "info"
    assert Env.PY_LOG_STYLE.get("", env, prefix="MY_APP_") == "plain"
    assert Env.PY_LOG_DATEFMT.get("missing", env, prefix="MY_APP_") == "missing"


def test_env_get_uses_os_environ_with_prefix() -> None:
    with mock.patch.dict(os.environ, {"MY_APP": "debug"}, clear=True):
        assert Env.PY_LOG.get(prefix="MY_APP_") == "debug"


def test_build_dict_config_from_env_respects_prefix() -> None:
    with mock.patch.dict(
        os.environ,
        {
            "MY_APP": "warning",
            "MY_APP_STYLE": "plain",
            "MY_APP_STREAM": "stdout",
            "MY_APP_FMT": "%(message)s",
        },
        clear=True,
    ):
        cfg = build_dict_config_from_env(prefix="MY_APP_")

    assert cfg["root"]["level"] == "WARNING"
    assert cfg["handlers"]["envlog_console"]["stream"] == "ext://sys.stdout"
    assert cfg["formatters"]["envlog"]["format"] == "%(message)s"


def test_merge_env_into_dict_config_uses_prefix_when_env_is_missing() -> None:
    base = {"handlers": {"existing": {"class": "logging.NullHandler"}}}
    with mock.patch.dict(
        os.environ,
        {
            "MY_APP": "info",
            "MY_APP_STYLE": "pretty",
            "MY_APP_DISABLE_EXISTING": "1",
        },
        clear=True,
    ):
        merged = merge_env_into_dict_config(base, prefix="MY_APP_")

    assert merged["handlers"]["existing"]["class"] == "logging.NullHandler"
    assert merged["disable_existing_loggers"] is True
    assert merged["root"]["level"] == "INFO"
    assert merged["formatters"]["envlog"]["()"] == "logging_conf.formatter.pretty.PrettyFormatter"
