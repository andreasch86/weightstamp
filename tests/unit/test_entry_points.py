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

"""Tests of the two ways to start the command.

The installed ``weightstamp`` script and ``python -m weightstamp`` are run
as separate processes, so that the exit status is the one a shell sees. The
module behind ``python -m`` is also run inside the test process.
"""

from collections.abc import Callable
import runpy
import shutil
import subprocess
import sys
import sysconfig

import pytest


# A function that returns the start of a command line.
type _EntryPoint = Callable[[], list[str]]


def _installed_script() -> list[str]:
    """Returns the command line of the installed ``weightstamp`` script."""
    script = shutil.which("weightstamp", path=sysconfig.get_path("scripts"))
    assert script is not None, "the weightstamp script is not installed"
    return [script]


def _module() -> list[str]:
    """Returns the command line of ``python -m weightstamp``."""
    return [sys.executable, "-m", "weightstamp"]


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    """Runs a command built by this module and captures its output.

    The process inherits the environment that the shared fixtures prepare:
    a fixed width and no colour.
    """
    # The command is the interpreter or the script of this environment,
    # followed by arguments written in this file.
    return subprocess.run(  # noqa: S603
        command, capture_output=True, check=False, text=True, timeout=120
    )


_ENTRY_POINTS = pytest.mark.parametrize(
    "entry_point", [_installed_script, _module], ids=["script", "module"]
)


@_ENTRY_POINTS
@pytest.mark.parametrize("arguments", [[], ["--help"]], ids=["plain", "help"])
def test_help_and_plain_invocation_exit_with_status_zero(
    entry_point: _EntryPoint, arguments: list[str], notice: str
) -> None:
    """Both show the notice as a line of its own and exit with status 0."""
    result = _run([*entry_point(), *arguments])

    assert result.returncode == 0
    assert result.stderr == ""
    lines = result.stdout.splitlines()
    assert lines[0] == "usage: weightstamp [-h] [--version]"
    assert lines[2] == notice


@_ENTRY_POINTS
def test_version_exits_with_status_zero(
    entry_point: _EntryPoint, declared_version: str
) -> None:
    """``--version`` prints one line and exits with status 0."""
    result = _run([*entry_point(), "--version"])

    assert result.returncode == 0
    assert result.stdout == f"weightstamp {declared_version}\n"
    assert result.stderr == ""


@_ENTRY_POINTS
def test_usage_error_exits_with_status_two(entry_point: _EntryPoint) -> None:
    """An unknown argument is reported on standard error with status 2."""
    result = _run([*entry_point(), "--frobnicate"])

    assert result.returncode == 2
    assert result.stdout == ""
    assert "unrecognized arguments: --frobnicate" in result.stderr


def test_running_the_module_as_main_runs_the_command(
    declared_version: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Executed as ``__main__``, the module exits with the command's status."""
    monkeypatch.setattr(sys, "argv", ["weightstamp", "--version"])

    with pytest.raises(SystemExit) as raised:
        runpy.run_module("weightstamp", run_name="__main__")

    assert raised.value.code == 0
    assert capsys.readouterr().out == f"weightstamp {declared_version}\n"


def test_plain_run_of_the_module_exits_with_status_zero(
    notice: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Executed as ``__main__`` without arguments, it exits with status 0."""
    monkeypatch.setattr(sys, "argv", ["weightstamp"])

    with pytest.raises(SystemExit) as raised:
        runpy.run_module("weightstamp", run_name="__main__")

    assert raised.value.code == 0
    assert capsys.readouterr().out.splitlines()[2] == notice


def test_loading_the_module_under_its_own_name_runs_nothing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Loaded as an ordinary module, it neither prints nor exits."""
    runpy.run_module("weightstamp.__main__")

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""
