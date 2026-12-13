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

"""A temporary Git repository for the tests of the gates."""

from collections.abc import Mapping, Sequence
import pathlib

from devtools import _git


PERSON = "Ada Tester <ada@example.org>"
SIGNED_OFF = f"Signed-off-by: {PERSON}"
ASSISTANT = "Claude <noreply@anthropic.com>"
ASSISTED = "Assisted-by: Claude (Anthropic)"
BOT = "dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>"


class GitRepo:
    """A repository made with ``git init`` in a temporary directory.

    The committer and default author is ``PERSON``, set in the repository's
    own configuration. Nothing here depends on the object format Git
    chooses, and the ``git`` fixture environment in ``conftest.py`` keeps
    the user's and the system's configuration out.

    Attributes:
        root: The working tree.
    """

    def __init__(
        self, root: pathlib.Path, object_format: str | None = None
    ) -> None:
        """Creates the repository.

        Args:
            root: Where to create it; made if missing.
            object_format: ``sha1`` or ``sha256``; Git's default if ``None``.
        """
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        extra = (
            []
            if object_format is None
            else [f"--object-format={object_format}"]
        )
        self.git("init", "--quiet", "--initial-branch=main", *extra)
        self.git("config", "user.name", "Ada Tester")
        self.git("config", "user.email", "ada@example.org")
        self.git("config", "core.autocrlf", "false")

    def git(self, *arguments: str) -> str:
        """Runs Git in the working tree and returns its standard output."""
        return _git.run(arguments, self.root)

    def write(self, path: str, text: str) -> pathlib.Path:
        """Writes a text file, with LF line endings on every platform."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        return target

    def track(self, files: Mapping[str, str]) -> None:
        """Writes the files and adds them to the index, without a commit."""
        for path, text in files.items():
            self.write(path, text)
        self.git("add", "--all")

    def commit(
        self,
        subject: str,
        files: Mapping[str, str] | None = None,
        *,
        author: str | None = None,
        trailers: Sequence[str] = (),
    ) -> str:
        """Commits the given files, or nothing, and returns the commit.

        Args:
            subject: The first line of the message.
            files: Paths and contents to write and commit.
            author: ``Name <e-mail>``; ``PERSON`` if ``None``.
            trailers: Trailer lines for the end of the message.

        Returns:
            The new commit's full object name.
        """
        self.track(files or {})
        arguments = ["commit", "--quiet", "--allow-empty", "-m", subject]
        if trailers:
            arguments += ["-m", "\n".join(trailers)]
        if author is not None:
            arguments.append(f"--author={author}")
        self.git(*arguments)
        return self.head()

    def head(self) -> str:
        """Returns the full object name of the current commit."""
        return self.git("rev-parse", "HEAD").strip()
