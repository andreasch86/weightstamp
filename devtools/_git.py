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

"""The one place the gates call the Git command line."""

from collections.abc import Sequence
import os
import pathlib
import shutil
import subprocess
from typing import Final


# Git translates its messages where its translations are installed; the C
# locale keeps them in English, so that a gate can read them. GNU gettext
# does not consult LANGUAGE under the C locale; it is emptied all the same.
_LOCALE: Final = {"LC_ALL": "C", "LANGUAGE": ""}


class GitError(Exception):
    """Git is not installed, or a Git command failed."""


def run(arguments: Sequence[str], cwd: pathlib.Path) -> str:
    """Runs Git and returns what it wrote to standard output.

    Git runs in the C locale, so that its messages are in English whatever
    the caller's language; the rest of the environment is passed on.

    Args:
        arguments: The arguments after ``git``.
        cwd: The directory to run in.

    Returns:
        Standard output, decoded as UTF-8.

    Raises:
        GitError: If Git is not on ``PATH``, cannot be started in ``cwd``,
            or exits with a non-zero status.
    """
    executable = shutil.which("git")
    if executable is None:
        raise GitError("git was not found on PATH")
    command = [executable, *arguments]
    try:
        # The executable is resolved to a full path, the arguments are a
        # list and no shell is involved.
        result = subprocess.run(  # noqa: S603
            command,
            cwd=cwd,
            capture_output=True,
            check=False,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, **_LOCALE},
        )
    except OSError as error:
        raise GitError(f"git could not be started in {cwd}: {error}") from error
    if result.returncode != 0:
        raise GitError(
            f"git {' '.join(arguments)} failed in {cwd} "
            f"(exit status {result.returncode}): {result.stderr.strip()}"
        )
    return result.stdout


def tracked_files(root: pathlib.Path) -> list[str]:
    """Lists the tracked files below ``root`` that exist as regular files.

    A path that is in the index but is not a regular file in the working
    tree (deleted but not yet staged, or a submodule) is left out: there is
    nothing in it to check.

    Args:
        root: A directory inside a Git working tree.

    Returns:
        Paths relative to ``root``, with ``/`` separators, sorted.

    Raises:
        GitError: If ``root`` is not inside a Git working tree.
    """
    listing = run(["ls-files", "-z"], root)
    paths = [path for path in listing.split("\0") if path]
    return sorted(path for path in paths if (root / path).is_file())
