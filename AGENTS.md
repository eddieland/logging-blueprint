# AGENTS.md

Instructions for any agent working in this repository.

logging-blueprint configures Python's standard `logging` module from environment variables. It is published on PyPI and
still experimental. `README.md` holds the variables, the design goals and the non-goals: read it before you add a
feature.

## Commands

```sh
make install                                         # uv sync, with every extra and dev tool
make lint                                            # codespell, ruff and pyrefly (strict); it rewrites files
make test                                            # every test
uv run pytest tests/test_conf.py                     # one file; add -k <name> for one test, -s to see its output
make build                                           # the wheel
make all                                             # lint, test, build
uv run --isolated --all-extras --python 3.10 pytest  # the tests on another Python, beside the project's environment
```

Always use `uv` to run code and manage dependencies (`uv sync`, `uv run`, `uv add`); never `pip` or `python` directly.

## How to work

- Work on a branch and open a pull request; never push to `main`. One concern per pull request, kept small.
- Pull requests are squash-merged, so the title (or a single commit's subject) becomes the commit on `main`: give both
  the same words, ones a person can read, with a conventional commit prefix.
- Before you open one, run `make lint` and `make test`: no lint warning, no type error, no failing test. Say in it what
  changed, how you checked it and what you could not check.
- Open it as a draft. A fresh reviewer (an agent that did not write it) reads the diff, and its findings are settled,
  before it merges. Leave merging to Eddie unless he says otherwise.
- Record in the repository what a future session needs (a decision, a trap, a measurement): nothing else is kept.
- Say so when a change breaks the public API. Breaking it is allowed when justified, until 1.0; from 1.0 on, interfaces
  are locked and new behavior is additive. Do not add code for backward compatibility unless the user confirmed that it
  is necessary.
- Ask the user before you turn off a lint or type checker rule for the whole project in `pyproject.toml`. A
  `# pyrefly: ignore[error-code]` on one line is only for a finding you know is not a real problem and is hard to fix.
- Never create, move or delete a `v*` tag, and never publish a release: a published GitHub release uploads to PyPI.

## Traps

- CI runs `make lint`, which fixes the formatting in its own checkout and passes. Unformatted code does not fail there:
  run it yourself and commit what it changed.
- The package has no runtime dependencies. JSON output needs the `json` extra (`python-json-logger`), and a test that
  needs it is marked `json_extra`: CI runs the rest with `-m "not json_extra"`.
- Python 3.10 is supported. pyrefly checks for the Python of the environment, so add `--python-version 3.10` to
  `uv run pyrefly check` to find what 3.10 does not have; CI checks on every supported Python.
- `typing_extensions` is not a dependency of the package, and the dev tools bring it on Python 3.10 only, so the tests
  do not show that an import of it fails for users there. Code in `src/` that needs it at run time, `@override` on
  Python 3.10 or 3.11 included, needs the dependency added first. Do not add a dependency for this without asking.

## Conventions the linter does not check

- Absolute imports only (`from logging_blueprint.env import Env`), and `from __future__ import annotations` in every
  file with types.
- `@override` belongs on a method that overrides one of a base class. It needs Python 3.12 or `typing_extensions` (see
  Traps), so until then such a method has `# pyrefly: ignore[missing-override-decorator]`.
- Never import `Optional`: write `str | None`, `list[str]`, `dict[str, int]`. Take `Callable` and the like from
  `collections.abc`.
- Never change or drop an existing comment, docstring or log statement unless it is directly part of the fix, or the
  user asked for a cleanup.
- A comment says why, never what the code already shows or what you just changed. No numbered steps, no decorated
  headings, no emojis or special characters such as ① or –.
- No emojis in output unless they mark success or failure.
- A docstring gives context and pitfalls, not what the names and types say. List arguments and return values only when
  they are not obvious.
- Never put a multi-line string flush against the left margin: use `textwrap.dedent`.
- No trivial wrapper that only delegates to a member. Prefix an unused parameter with an underscore.

## Tests

- Every change is covered by a test, and none is trivial (a constant's value, that a library works).
- `CONTRIBUTING.md`, "Testing strategy", says how the end-to-end tests run an example script from
  `tests/resources/examples` in a subprocess: read it before you add one.
- Longer tests go in `tests/test_<name>.py`. A simple one may be an inline function below a `## Tests` comment in the
  module it tests, and must not import pytest. No throwaway test files, and no `if __name__ == "__main__":` for testing.
- Avoid pytest's `monkeypatch`: use `from unittest import mock`, as a context manager. Mock what depends on the
  environment (a TTY, variables, the platform).
- Plain `assert x == 5`, with no message or comment that repeats it. Never `assert False`: raise
  `AssertionError("why")`. No parametrized tests, fixtures or `pytest.raises` unless a complex test needs them.
