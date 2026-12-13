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

"""Tests of the ``weightstamp`` command, run inside the test process."""

import contextlib
import io
import re
import sys

from hypothesis import given
from hypothesis import strategies as st
import pytest

from weightstamp.cli import main


_USAGE = "usage: weightstamp [-h] [--version]"


def _paragraphs(text: str) -> list[str]:
    """Splits help text into its paragraphs."""
    return text.strip("\n").split("\n\n")


@pytest.mark.parametrize("option", ["-h", "--help"])
def test_help_shows_the_notice_word_for_word(
    option: str, notice: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--help`` prints the notice, on one line, straight after the usage."""
    with pytest.raises(SystemExit) as raised:
        main.main([option])

    assert raised.value.code == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    paragraphs = _paragraphs(captured.out)
    assert paragraphs[0] == _USAGE
    assert paragraphs[1] == notice


def test_plain_invocation_prints_the_help_and_succeeds(
    notice: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Without arguments the command prints the same help and returns 0."""
    with pytest.raises(SystemExit):
        main.main(["--help"])
    help_text = capsys.readouterr().out

    status = main.main([])

    assert status == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert captured.out == help_text
    assert _paragraphs(captured.out)[1] == notice


def test_help_lists_options_and_no_commands(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The help names both options and none of the commands planned."""
    with pytest.raises(SystemExit):
        main.main(["--help"])

    help_text = capsys.readouterr().out
    assert "-h, --help" in help_text
    assert "--version" in help_text
    words = set(re.findall(r"[a-z]+", help_text.lower()))
    assert words.isdisjoint({"sign", "verify", "inspect", "keygen"})


def test_version_prints_the_program_name_and_the_version(
    declared_version: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """``--version`` prints ``weightstamp <version>`` and exits with 0."""
    with pytest.raises(SystemExit) as raised:
        main.main(["--version"])

    assert raised.value.code == 0
    captured = capsys.readouterr()
    assert captured.out == f"weightstamp {declared_version}\n"
    assert captured.err == ""


def test_arguments_default_to_those_of_the_process(
    declared_version: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Called without a list, the command reads ``sys.argv``."""
    monkeypatch.setattr(sys, "argv", ["another-name", "--version"])

    with pytest.raises(SystemExit) as raised:
        main.main()

    assert raised.value.code == 0
    assert capsys.readouterr().out == f"weightstamp {declared_version}\n"


@pytest.mark.parametrize(
    ("arguments", "complaint"),
    [
        (["--frobnicate"], "unrecognized arguments: --frobnicate"),
        (["sign"], "unrecognized arguments: sign"),
        (["verify", "model"], "unrecognized arguments: verify model"),
        (["inspect"], "unrecognized arguments: inspect"),
        (["--vers"], "unrecognized arguments: --vers"),
        (["--version=1"], "ignored explicit argument '1'"),
    ],
    ids=[
        "unknown-option",
        "sign",
        "verify",
        "inspect",
        "abbreviated-option",
        "value-for-version",
    ],
)
def test_usage_error_exits_with_status_two(
    arguments: list[str], complaint: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Anything the command does not know is a usage error: status 2."""
    with pytest.raises(SystemExit) as raised:
        main.main(arguments)

    assert raised.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(_USAGE + "\n")
    assert complaint in captured.err


def test_parser_keeps_its_name_whatever_the_process_is_called(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The program name in help and errors is always ``weightstamp``."""
    monkeypatch.setattr(sys, "argv", ["another-name"])

    assert main.build_parser().prog == "weightstamp"


_KNOWN_ARGUMENTS = st.sampled_from(["-h", "--help", "--version", "--", "-"])


@given(arguments=st.lists(st.one_of(st.text(), _KNOWN_ARGUMENTS), max_size=6))
def test_any_arguments_end_in_help_version_or_usage_error(
    arguments: list[str],
) -> None:
    """Whatever it is given, the command ends in one of three ways.

    It prints the help, which carries the notice, or its version, with
    status 0; or it reports a usage error with status 2. It never ends with
    another status or another exception.
    """
    out = io.StringIO()
    err = io.StringIO()
    status: int | str | None
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = main.main(arguments)
        except SystemExit as raised:
            status = raised.code

    if status == 0:
        assert err.getvalue() == ""
        assert out.getvalue().startswith((_USAGE + "\n", "weightstamp "))
    else:
        assert status == 2
        assert out.getvalue() == ""
        assert err.getvalue().startswith(_USAGE + "\n")
