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

"""Tests for the licence-header check."""

import pathlib
import runpy
import sys

import pytest

from devtools import headers
from tests.devtools.gitrepo import GitRepo


HEADER = "\n".join(
    ["# Copyright 2026 The weightstamp Authors", *headers.HEADER_LINES, ""]
)
BODY = '\n"""A module."""\n'
ADR = (
    pathlib.Path(__file__).parents[2]
    / "docs"
    / "decisions"
    / "0004-licensing-and-attribution-policy.md"
)


def test_the_header_is_the_one_in_the_decision_record() -> None:
    """The checked text is, word for word, the header given in ADR 0004."""
    record = ADR.read_text(encoding="utf-8")
    block = record.split("```text\n")[1].split("```")[0]
    assert block == HEADER


def test_the_header_names_the_licence_and_the_holder() -> None:
    """The fixed lines are the standard Apache header, pinned here."""
    assert headers.COPYRIGHT_LINE.pattern == (
        "# Copyright [0-9]{4} The weightstamp Authors"
    )
    assert headers.HEADER_LINES == (
        "#",
        '# Licensed under the Apache License, Version 2.0 (the "License");',
        "# you may not use this file except in compliance with the License.",
        "# You may obtain a copy of the License at",
        "#",
        "#     http://www.apache.org/licenses/LICENSE-2.0",
        "#",
        "# Unless required by applicable law or agreed to in writing, software",
        '# distributed under the License is distributed on an "AS IS" BASIS,',
        "# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, "
        "either express or implied.",
        "# See the License for the specific language governing permissions and",
        "# limitations under the License.",
    )


def test_a_file_that_starts_with_the_header_passes() -> None:
    """The header on the first line is accepted."""
    assert headers.first_wrong_line(HEADER + BODY) is None


def test_the_header_alone_passes() -> None:
    """A file that is nothing but the header is accepted."""
    assert headers.first_wrong_line(HEADER) is None


def test_a_shebang_may_come_first() -> None:
    """Only a ``#!`` line may stand before the header."""
    script = "#!/usr/bin/env bash\n" + HEADER + "\nset -eu\n"
    assert headers.first_wrong_line(script) is None


def test_any_four_digit_year_is_accepted() -> None:
    """The year is the year the file was created, so it varies."""
    assert headers.first_wrong_line(HEADER.replace("2026", "2031")) is None


@pytest.mark.parametrize(
    ("text", "line"),
    [
        pytest.param("", 1, id="empty file"),
        pytest.param('"""A module."""\n', 1, id="no header"),
        pytest.param("#!/bin/sh\n", 2, id="shebang only"),
        pytest.param("#!/bin/sh\n\n" + HEADER, 2, id="blank after shebang"),
        pytest.param("\n" + HEADER, 1, id="blank line first"),
        pytest.param("# a comment\n" + HEADER, 1, id="comment first"),
        pytest.param(HEADER.replace("2026", "26"), 1, id="two-digit year"),
        pytest.param(
            HEADER.replace("2026", "2026-2027"), 1, id="range of years"
        ),
        pytest.param(
            HEADER.replace("The weightstamp Authors", "Somebody Else"),
            1,
            id="another holder",
        ),
        pytest.param(
            HEADER.replace("Authors\n", "Authors and Somebody Else\n"),
            1,
            id="a second holder",
        ),
        pytest.param(
            HEADER.replace("Version 2.0", "Version 3.0"), 3, id="altered line"
        ),
        pytest.param(
            HEADER.replace("#\n# Licensed", "# Licensed"), 2, id="missing line"
        ),
        pytest.param(
            "\n".join(HEADER.splitlines()[:6]) + "\n", 7, id="cut short"
        ),
        pytest.param(
            HEADER.replace("under the License.\n", "under the License. \n"),
            13,
            id="trailing space on the last line",
        ),
        pytest.param(
            "#!/bin/sh\n" + HEADER.replace("AS IS", "as is"),
            11,
            id="altered after a shebang",
        ),
    ],
)
def test_a_missing_or_altered_header_is_located(text: str, line: int) -> None:
    """The first line that is missing or differs is reported."""
    assert headers.first_wrong_line(text) == line


def test_every_offending_python_and_shell_file_is_reported(
    repo: GitRepo,
) -> None:
    """Each tracked ``.py`` and ``.sh`` file without the header is named."""
    repo.track(
        {
            "good.py": HEADER + BODY,
            "tools/good.sh": "#!/bin/sh\n" + HEADER,
            "bad.py": BODY,
            "src/pkg/__init__.py": "",
            "tools/bad.sh": "#!/bin/sh\necho hello\n",
            "notes.md": "no header needed\n",
            "data.toml": "a = 1\n",
        }
    )
    assert headers.check(repo.root) == [
        "bad.py:1: the licence header of ADR 0004 is missing or altered here",
        "src/pkg/__init__.py:1: the licence header of ADR 0004 is missing "
        "or altered here",
        "tools/bad.sh:2: the licence header of ADR 0004 is missing or "
        "altered here",
    ]


def test_untracked_files_are_not_checked(repo: GitRepo) -> None:
    """Only tracked files are in scope."""
    repo.track({"good.py": HEADER})
    repo.write("scratch.py", BODY)
    assert headers.check(repo.root) == []


def test_a_file_that_is_not_utf8_is_reported(repo: GitRepo) -> None:
    """A source file that cannot be decoded cannot carry the header."""
    repo.track({"latin.py": HEADER})
    (repo.root / "latin.py").write_bytes(b"\xff\xfe# not UTF-8\n")
    assert headers.check(repo.root) == [
        "latin.py:1: the file is not valid UTF-8"
    ]


def test_main_passes_on_a_clean_repository(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 0 and a one-line summary when every file is in order."""
    repo.track({"good.py": HEADER + BODY})
    assert headers.main(["--root", str(repo.root)]) == 0
    assert capsys.readouterr().out == (
        "headers: every tracked .py and .sh file has the header\n"
    )


def test_main_fails_and_names_file_and_line(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 1, with each offending file and line on its own line."""
    repo.track({"bad.py": BODY, "worse.sh": "echo\n"})
    assert headers.main(["--root", str(repo.root)]) == 1
    output = capsys.readouterr().out.splitlines()
    assert output[0].startswith("bad.py:1: ")
    assert output[1].startswith("worse.sh:1: ")
    assert output[2] == "headers: 2 file(s) without the licence header"


def test_main_cannot_run_outside_a_repository(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 2, with Git's reason on standard error."""
    assert headers.main(["--root", str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("headers: git ls-files -z failed")


def test_the_module_runs_as_a_script(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``python -m devtools.headers`` exits with the status of ``main``."""
    repo.track({"bad.py": BODY})
    monkeypatch.chdir(repo.root)
    monkeypatch.setattr(sys, "argv", ["headers"])
    monkeypatch.delitem(sys.modules, "devtools.headers")
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("devtools.headers", run_name="__main__")
    assert raised.value.code == 1
