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

"""Licence-header check (ADR 0004).

Every tracked ``.py`` and ``.sh`` file must start with the Apache header
given in ADR 0004, naming The weightstamp Authors. Only a ``#!`` line may
come before it. The year in the first line is the year the file was created,
so any four-digit year is accepted; every other line must match exactly.

Run as ``python -m devtools.headers`` from the repository root.
"""

import argparse
from collections.abc import Sequence
import pathlib
import re
import sys
from typing import Final

from devtools import _git


SUFFIXES: Final = (".py", ".sh")

COPYRIGHT_LINE: Final = re.compile(
    r"# Copyright [0-9]{4} The weightstamp Authors"
)

# The lines after the copyright line, word for word as in ADR 0004.
HEADER_LINES: Final = tuple(
    """\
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
""".splitlines()
)


def first_wrong_line(text: str) -> int | None:
    """Finds where ``text`` departs from the required header.

    Args:
        text: The whole content of a source file.

    Returns:
        ``None`` if the file starts with the header, after an optional
        ``#!`` line; otherwise the 1-based number of the first line that
        is missing or differs.
    """
    lines = text.splitlines()
    start = 1 if lines and lines[0].startswith("#!") else 0
    found = lines[start : start + 1 + len(HEADER_LINES)]
    if not found or COPYRIGHT_LINE.fullmatch(found[0]) is None:
        return start + 1
    for offset, expected in enumerate(HEADER_LINES, start=1):
        if offset >= len(found) or found[offset] != expected:
            return start + offset + 1
    return None


def check(root: pathlib.Path) -> list[str]:
    """Checks every tracked Python and shell file below ``root``.

    Args:
        root: The repository root.

    Returns:
        One message per offending file, each starting ``path:line:``.

    Raises:
        devtools._git.GitError: If ``root`` is not a Git working tree.
    """
    problems = []
    for path in _git.tracked_files(root):
        if not path.endswith(SUFFIXES):
            continue
        try:
            text = (root / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            problems.append(f"{path}:1: the file is not valid UTF-8")
            continue
        line = first_wrong_line(text)
        if line is not None:
            problems.append(
                f"{path}:{line}: the licence header of ADR 0004 is missing "
                "or altered here"
            )
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the licence-header check.

    Args:
        argv: Command-line arguments; ``sys.argv[1:]`` if ``None``.

    Returns:
        0 if every file carries the header, 1 if any does not, 2 if the
        check could not run.
    """
    parser = argparse.ArgumentParser(
        prog="python -m devtools.headers",
        description=(
            "Check that every tracked .py and .sh file starts with the "
            "licence header given in ADR 0004."
        ),
    )
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=pathlib.Path("."),
        help="repository root (default: the current directory)",
    )
    arguments = parser.parse_args(argv)
    try:
        problems = check(arguments.root)
    except _git.GitError as error:
        sys.stderr.write(f"headers: {error}\n")
        return 2
    for problem in problems:
        sys.stdout.write(f"{problem}\n")
    if problems:
        sys.stdout.write(
            f"headers: {len(problems)} file(s) without the licence header\n"
        )
        return 1
    sys.stdout.write("headers: every tracked .py and .sh file has the header\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
