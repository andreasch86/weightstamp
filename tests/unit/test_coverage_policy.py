# Copyright 2026 The weightstamp Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests of the coverage policy in ``pyproject.toml`` (ADR 0009).

The policy is 100 % of lines and branches with no exclusion of any kind.
The first tests pin the configuration and where it is read from; the last
measures a small sample under that configuration, in a separate process, and
checks that none of the usual ways of hiding code from the measurement has
any effect.

Which file pytest reads its own settings from is checked once more, at the
start of every run, by ``tests/conftest.py``; a test below shows that check
stopping a run.
"""

import json
import pathlib
import shutil
import subprocess
import sys
import tomllib
import types
from typing import cast

import pytest

from tests import conftest


# Every construct below is one that coverage.py leaves out of its report by
# default. The sample runs one path through each function.
_SAMPLE = """\
from typing import TYPE_CHECKING
from typing import Protocol

if TYPE_CHECKING:
    import decimal


class Shape(Protocol):
    def area(self) -> float: ...


def marked_line(flag: bool) -> int:
    if flag:
        return 1  # pragma: no cover
    return 0


def marked_branch(flag: bool) -> int:
    value = 0
    if flag:  # pragma: no branch
        value = 1
    return value


marked_line(False)
marked_branch(True)
"""


def _line_of(fragment: str) -> int:
    """Returns the number of the sample's first line holding a fragment."""
    lines = _SAMPLE.splitlines()
    return 1 + next(i for i, line in enumerate(lines) if fragment in line)


def _coverage(
    arguments: list[str], directory: pathlib.Path
) -> subprocess.CompletedProcess[str]:
    """Runs coverage.py with this interpreter in a directory."""
    # The command is this interpreter and arguments written in this file.
    return subprocess.run(  # noqa: S603
        [sys.executable, "-m", "coverage", *arguments],
        capture_output=True,
        check=False,
        cwd=directory,
        text=True,
        timeout=120,
    )


def test_coverage_tables_hold_the_policy_and_nothing_else(
    repository_root: pathlib.Path,
) -> None:
    """The configuration is exactly the policy: any new key fails here."""
    with (repository_root / "pyproject.toml").open("rb") as stream:
        tables = tomllib.load(stream)["tool"]["coverage"]

    assert tables == {
        "run": {"branch": True, "source": ["src/weightstamp", "devtools"]},
        "report": {
            "fail_under": 100,
            "show_missing": True,
            "exclude_lines": [],
            "partial_branches": [],
        },
    }


def test_pytest_options_ask_for_coverage_with_pyproject_settings(
    repository_root: pathlib.Path, pytestconfig: pytest.Config
) -> None:
    """The options of every run ask for coverage, read from one file.

    pytest measures coverage only because its options say so, and
    coverage.py would read a ``.coveragerc`` before ``pyproject.toml``. The
    options are pinned here, with the configuration file named in them: as
    written in ``pyproject.toml``, and as in force in this run, so that
    ``-o addopts=...`` on the command line fails here too. ``--no-cov`` on
    the command line still switches measurement off: the replay of test
    commits runs that way on purpose, and the command in the workflow is
    left to review (ADR 0009).
    """
    pinned = [
        "--import-mode=importlib",
        "--cov",
        "--cov-config=pyproject.toml",
        "--cov-report=term-missing",
    ]
    with (repository_root / "pyproject.toml").open("rb") as stream:
        written = tomllib.load(stream)["tool"]["pytest"]["addopts"]

    assert written == pinned
    assert pytestconfig.getini("addopts") == pinned


def test_no_other_file_configures_pytest_or_coverage(
    repository_root: pathlib.Path,
) -> None:
    """No file that pytest or coverage.py would read for settings exists.

    pytest prefers each of the first four names to ``pyproject.toml``, and
    one of them, even empty, would replace every option, ``--cov``
    included. coverage.py would read the last three.
    """
    others = [
        "pytest.toml",
        ".pytest.toml",
        "pytest.ini",
        ".pytest.ini",
        ".coveragerc",
        "setup.cfg",
        "tox.ini",
    ]
    found = [name for name in others if (repository_root / name).exists()]
    assert found == []


@pytest.mark.parametrize(
    "name", ["pytest.toml", ".pytest.toml", "pytest.ini", ".pytest.ini"]
)
def test_a_run_with_settings_from_another_file_stops(
    repository_root: pathlib.Path, tmp_path: pathlib.Path, name: str
) -> None:
    """``tests/conftest.py`` stops a run that read another settings file.

    The other file is named on the command line, so that nothing is written
    into the repository; pytest then takes it in place of
    ``pyproject.toml``, as it would take one found at the root. Status 4 is
    pytest's usage error, given before any test is collected.
    """
    other = tmp_path / name
    other.write_text("[pytest]\n", encoding="utf-8")

    # The command is this interpreter and arguments written in this file.
    run = subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-m",
            "pytest",
            "-c",
            str(other),
            "--collect-only",
            "-q",
            str(repository_root / "tests"),
        ],
        capture_output=True,
        check=False,
        cwd=repository_root,
        text=True,
        timeout=120,
    )

    assert run.returncode == 4, run.stdout + run.stderr
    assert f"pytest read its settings from {other}," in run.stderr


@pytest.mark.parametrize(
    "name", ["pytest.toml", ".pytest.toml", "pytest.ini", ".pytest.ini"]
)
def test_a_settings_file_beside_pyproject_stops_the_run(
    repository_root: pathlib.Path, tmp_path: pathlib.Path, name: str
) -> None:
    """A settings file at the root, beside ``pyproject.toml``, stops a run.

    There the other file is in the same directory as ``pyproject.toml``, so
    the check has to compare the file's name as well. Copies of
    ``pyproject.toml`` and ``tests/conftest.py`` in a temporary directory
    stand in for the repository, so that nothing is written into it.
    """
    (tmp_path / "tests").mkdir()
    shutil.copy(repository_root / "tests" / "conftest.py", tmp_path / "tests")
    shutil.copy(repository_root / "pyproject.toml", tmp_path)
    other = tmp_path / name
    other.write_text("[pytest]\n", encoding="utf-8")

    # The command is this interpreter and arguments written in this file.
    run = subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-m",
            "pytest",
            "--collect-only",
            "-q",
            str(tmp_path / "tests"),
        ],
        capture_output=True,
        check=False,
        cwd=tmp_path,
        text=True,
        timeout=120,
    )

    assert run.returncode == 4, run.stdout + run.stderr
    assert f"pytest read its settings from {other}," in run.stderr


def test_a_link_to_pyproject_under_another_name_stops_the_run() -> None:
    """A ``pytest.toml`` that links to ``pyproject.toml`` is another file.

    pytest reads a ``pytest.toml`` for a ``[pytest]`` table, which
    ``pyproject.toml`` does not have, so through such a link the run would
    have no settings and no coverage gate. The check resolves links in the
    directory, not in the name, and stops it. A path whose ``resolve()``
    leads to ``pyproject.toml`` stands in for the link, which Windows makes
    only with a privilege; the settings file itself passes.
    """
    settings = conftest._SETTINGS_FILE
    link = types.SimpleNamespace(
        name="pytest.toml", parent=settings.parent, resolve=lambda: settings
    )

    with pytest.raises(pytest.UsageError, match="read its settings from"):
        conftest.pytest_configure(
            cast(pytest.Config, types.SimpleNamespace(inipath=link))
        )
    conftest.pytest_configure(
        cast(pytest.Config, types.SimpleNamespace(inipath=settings))
    )


def test_nothing_is_hidden_from_the_measurement(
    repository_root: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    """Pragmas, ellipsis bodies and type-checking blocks are all counted."""
    configuration = f"--rcfile={repository_root / 'pyproject.toml'}"
    data = f"--data-file={tmp_path / 'data'}"
    (tmp_path / "sample.py").write_text(_SAMPLE, encoding="utf-8")

    run = _coverage(
        ["run", configuration, data, "--source=.", "sample.py"], tmp_path
    )
    report = _coverage(
        ["json", configuration, data, "-o", "report.json"], tmp_path
    )

    assert run.returncode == 0, run.stderr
    # Status 2 is coverage.py's "below fail_under": the gate itself bites.
    assert report.returncode == 2, report.stderr
    with (tmp_path / "report.json").open(encoding="utf-8") as stream:
        (measured,) = json.load(stream)["files"].values()
    assert measured["excluded_lines"] == []
    assert measured["missing_lines"] == [
        _line_of("import decimal"),
        _line_of("return 1  # pragma: no cover"),
    ]
    sources_of_missing_branches = [
        source for source, _ in measured["missing_branches"]
    ]
    assert sources_of_missing_branches == [
        _line_of("if TYPE_CHECKING:"),
        _line_of("def area(self) -> float: ..."),
        _line_of("if flag:"),
        _line_of("if flag:  # pragma: no branch"),
    ]
