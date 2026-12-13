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
"""

import json
import pathlib
import subprocess
import sys
import tomllib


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


def test_every_test_run_measures_coverage_from_pyproject_alone(
    repository_root: pathlib.Path,
) -> None:
    """The gate is part of every run and has one source of settings.

    pytest measures coverage only because its options say so, and
    coverage.py would read a ``.coveragerc`` before ``pyproject.toml``. The
    options are pinned here, with the configuration file named in them.
    """
    with (repository_root / "pyproject.toml").open("rb") as stream:
        options = tomllib.load(stream)["tool"]["pytest"]["addopts"]

    assert options == [
        "--import-mode=importlib",
        "--cov",
        "--cov-config=pyproject.toml",
        "--cov-report=term-missing",
    ]


def test_no_other_file_configures_coverage(
    repository_root: pathlib.Path,
) -> None:
    """The files coverage.py would also read for settings do not exist."""
    others = [".coveragerc", "setup.cfg", "tox.ini"]
    found = [name for name in others if (repository_root / name).exists()]
    assert found == []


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
