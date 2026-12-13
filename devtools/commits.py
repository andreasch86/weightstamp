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

"""Commit gates (ADR 0010).

``check --base B --head H`` looks at the commits in ``B..H``, oldest first,
leaving merge commits out, and fails unless the three rules below hold. A
merge commit is held to none of them, not even for a change it makes
itself, beyond the merge: that is left to review, and the check names every
merge commit it left out so that a passing run does not hide one. The rules:

* every subject is a Conventional Commit, ``<type>[(scope)][!]: <text>``,
  with one of the types in ``TYPES``;
* every ``feat`` or ``fix`` commit that changes a file under ``src/`` or
  ``devtools/`` comes directly after a ``test`` commit: its parent, with
  any merge commits in between stepped over, is a ``test`` commit of the
  same range;
* the sign-off rule holds. A commit whose author e-mail is the assistant's
  must carry an ``Assisted-by:`` trailer that names the tool and must not
  carry ``Signed-off-by:`` - as a trailer or as a line anywhere else in its
  message. A commit by an automated account, whose author name ends in
  ``[bot]``, is exempt. Every other commit must carry a ``Signed-off-by:``
  trailer whose name and e-mail match its author. Telling the three apart
  by author is a convention, not proof of who wrote a commit.

``replay --base B --head H`` takes each such ``test`` then ``feat``/``fix``
pair, runs the test files that the ``test`` commit added or changed at that
commit, where they must fail, and again at the next commit, where they must
pass. It prints one line per pair: the "red then green" evidence. A ``feat``
or ``fix`` commit on code that has no ``test`` commit directly before it, or
whose ``test`` commit adds or changes no test file under ``tests/``, cannot
show that evidence and fails the replay as well. So does a pair in which,
between the ``test`` commit and the code commit, one of these changed: a
file under ``tests/``; a ``conftest.py`` at any depth; a ``pytest.ini``,
``.pytest.ini``, ``pytest.toml`` or ``.pytest.toml``; or pytest's settings
in ``pyproject.toml``, the ``[tool.pytest]`` table with
``[tool.pytest.ini_options]`` inside it, compared as parsed TOML, so that
the rest of that file may change. It does not matter whether the code
commit made the change or a side branch merged in between: the code has to
pass the tests as they were committed, under the same settings, and nothing
is run for such a pair.

Nothing else that decides how the tests run is compared, so the replay is
evidence for a reviewer, not proof. Anything outside ``tests/`` that the
tests import or read can still make a test pass dishonestly: code under
``src/`` or ``devtools/``; a helper module elsewhere in the tree,
importable because the project's pytest settings put the repository root
on the import path; the file that a test file committed as a link points
to. Nor are the dependencies compared: a pytest plugin, or another pytest,
that arrives with the code commit through ``pyproject.toml`` and
``uv.lock`` changes how the tests run and is not refused.

Red is a failed test run, told by the exit statuses pytest uses: 1, tests
ran and failed; 2, collection stopped, which is what importing a module that
does not exist yet does; 4, pytest could not start, which is what the same
import does from a ``conftest.py``. Any other status at the test commit - 5,
for one, when no test was collected - is not evidence and fails the replay.
The statuses cannot tell a failed test from a test runner that failed for
another reason, such as an environment that could not be installed; the
output of each run goes to standard error so that a reader can. Green is
exit status 0.

Each run happens in a temporary ``git worktree``, which is removed
afterwards; the test command is a parameter, to which the test files are
appended. From just before Git adds the worktree, a signal that asks the
process to stop - SIGTERM, and SIGHUP where there is one - is turned into
an exit, as Ctrl-C already is, so that the worktree is removed on the way
out: removed even while Git still holds it locked, as it does while it adds
it, and left alone if Git had not registered it yet. ``git worktree
prune`` is not used, as it would touch registrations that are not the
replay's. If the test command is running at that moment, it is asked to
end (on Windows it is ended at once), given ``GRACE_SECONDS`` seconds to do
so, and then killed. That reaches the command's own process only. With the
default command that is uv, which passes the request on to the pytest it
started; a process further down that ignores the request, or whose parent
does not pass it on, can outlive the replay, running in a worktree that no
longer exists. A stop in the instant Git takes to write a registration can
still leave part of one behind.

While Git removes the worktree, a request to stop, Ctrl-C included, waits:
the removal finishes, and then the request takes effect as it would have.
That holds for a request made to the replay's own process. Ctrl-C at a
terminal, or a signal sent to the whole process group, reaches Git's
process as well and can stop it part-way, which can leave a registration
behind that ``git worktree list`` shows as prunable.

A signal the process was started with ignored stays ignored: a replay run
under ``nohup`` is not stopped by a hangup. Afterwards each signal has the
handler it had before, the caller's own included. A process that is killed
outright leaves its worktree behind; ``git worktree list`` shows it and
``git worktree remove --force --force`` removes it, locked or not.

The test command has no time limit of its own: the CI job that runs the
replay has one. Its default runs pytest from the locked environment with
``--no-cov``: the project's pytest settings measure coverage and fail below
100 %, which a run of a few test files can never reach, so without that flag
no pair could turn green. Coverage is the business of the full test run, not
of the replay.

``merge-signoff --commit C`` fails unless ``C`` carries a ``Signed-off-by:``
trailer of a person. The check takes that to be ``Name <address>`` with a
name that is not empty and does not end in ``[bot]``, and an address - all
that stands between the angle brackets - with text on both sides of a
single at sign and no white space, which is neither the assistant's
``noreply@anthropic.com``, nor GitHub's own ``noreply@github.com``, nor a
bot's, whose part before the at sign ends in ``[bot]``; the address is
compared without regard to case. Nothing more is asked of the address, and
the check does not ask whose it is: that only the owner can merge is a
repository setting.

Run as ``python -m devtools.commits <sub-command>`` from the repository
root.
"""

import argparse
from collections.abc import Iterator, Sequence
import contextlib
import dataclasses
import fnmatch
import pathlib
import posixpath
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import tomllib
import types
from typing import Final, NoReturn

from devtools import _git


TYPES: Final = (
    "feat",
    "fix",
    "test",
    "docs",
    "refactor",
    "build",
    "ci",
    "chore",
    "perf",
    "style",
    "revert",
)

CODE_TYPES: Final = ("feat", "fix")
CODE_DIRECTORIES: Final = ("src/", "devtools/")
TEST_DIRECTORY: Final = "tests/"
TEST_FILE_PATTERNS: Final = ("test_*.py", "*_test.py")
# Files that decide how pytest runs the tests, wherever they are; and the
# file in which pytest's settings, and nothing else, count as well.
PYTEST_FILES: Final = (
    "conftest.py",
    "pytest.ini",
    ".pytest.ini",
    "pytest.toml",
    ".pytest.toml",
)
PYPROJECT: Final = "pyproject.toml"

ASSISTANT_EMAIL: Final = "noreply@anthropic.com"
BOT_SUFFIX: Final = "[bot]"
# Addresses that are nobody's own: the assistant's, and the one GitHub puts
# on commits it makes itself.
SERVICE_EMAILS: Final = (ASSISTANT_EMAIL, "noreply@github.com")

DEFAULT_COMMAND: Final = "uv run --locked pytest -q --no-cov"

# The exit statuses of the test command that mean a failed test run.
RED_STATUSES: Final = (1, 2, 4)

# How long a test command that has been asked to end may take before it is
# killed.
GRACE_SECONDS: Final = 5

# The signals that ask a process to stop and that Python, left alone, obeys
# without unwinding. SIGHUP does not exist on Windows.
STOP_SIGNALS: Final = tuple(
    signal.Signals[name]
    for name in ("SIGTERM", "SIGHUP")
    if name in signal.Signals.__members__
)

# The requests to stop that wait while the worktree is removed: the stop
# signals, and SIGINT, which Ctrl-C sends.
_PUT_OFF_SIGNALS: Final = (*STOP_SIGNALS, signal.SIGINT)

_SUBJECT: Final = re.compile(r"(?P<type>[a-z]+)(?:\([^()\s][^()]*\))?!?: \S.*")
_IDENTITY: Final = re.compile(r"(?P<name>.*?)\s*<(?P<email>[^<>]*)>")
_ADDRESS: Final = re.compile(r"[^@\s]+@[^@\s]+")
_RED_STATUSES_IN_WORDS: Final = (
    ", ".join(map(str, RED_STATUSES[:-1])) + f" or {RED_STATUSES[-1]}"
)
_SIGNOFF_LINE: Final = re.compile(r"\s*signed-off-by\s*:", re.IGNORECASE)
_FORMAT: Final = "%H%x00%P%x00%an%x00%ae%x00%s%x00%(trailers:only,unfold)%x00%B"


class ReplayError(Exception):
    """The test command could not be started."""


@dataclasses.dataclass(frozen=True)
class Commit:
    """What the gates need to know about one commit.

    Attributes:
        revision: The full object name.
        parents: The full object names of its parents, first parent first.
        author_name: The author's name.
        author_email: The author's e-mail address.
        subject: The first line of the message.
        message: The whole message, without the line ends that close it.
        trailers: The message's trailers as ``(key, value)``, keys in
            lower case.
        changes: The files the commit changes, as ``(status, path)`` with
            Git's one-letter status; empty for a merge commit.
    """

    revision: str
    parents: tuple[str, ...]
    author_name: str
    author_email: str
    subject: str
    message: str
    trailers: tuple[tuple[str, str], ...]
    changes: tuple[tuple[str, str], ...]

    @property
    def is_merge(self) -> bool:
        """Whether the commit has more than one parent."""
        return len(self.parents) > 1

    @property
    def label(self) -> str:
        """A short name for messages: abbreviated object name and subject."""
        return f'{self.revision[:12]} "{self.subject}"'

    @property
    def kind(self) -> str | None:
        """The Conventional Commit type, or ``None`` if there is none."""
        found = _SUBJECT.fullmatch(self.subject)
        if found is None or found.group("type") not in TYPES:
            return None
        return found.group("type")

    @property
    def needs_test(self) -> bool:
        """Whether the order rule applies: ``feat`` or ``fix`` on code."""
        return self.kind in CODE_TYPES and any(
            path.startswith(CODE_DIRECTORIES) for _, path in self.changes
        )

    @property
    def test_files(self) -> list[str]:
        """The test files this commit adds or changes."""
        return [
            path
            for status, path in self.changes
            if status in ("A", "M")
            and path.startswith(TEST_DIRECTORY)
            and any(
                fnmatch.fnmatchcase(posixpath.basename(path), pattern)
                for pattern in TEST_FILE_PATTERNS
            )
        ]

    @property
    def signoff_lines(self) -> list[str]:
        """Every line of the message that starts ``Signed-off-by:``.

        Wider than the trailers: Git reads trailers from the last paragraph
        only, and a sign-off written above it is still a sign-off to a
        reader, and to tooling that searches the whole message.
        """
        return [
            line.strip()
            for line in self.message.splitlines()
            if _SIGNOFF_LINE.match(line)
        ]

    def values(self, key: str) -> list[str]:
        """Returns the values of every trailer named ``key``.

        Args:
            key: The trailer's name; case does not matter.
        """
        return [value for name, value in self.trailers if name == key.lower()]


def load_commit(root: pathlib.Path, revision: str) -> Commit:
    """Reads one commit.

    Args:
        root: The repository.
        revision: Any name Git resolves to a commit.

    Returns:
        The commit.

    Raises:
        devtools._git.GitError: If Git cannot resolve or read it.
    """
    name = _git.run(
        ["rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"],
        root,
    ).strip()
    shown = _git.run(
        [
            "show",
            "--no-patch",
            "--no-show-signature",
            f"--format={_FORMAT}",
            name,
        ],
        root,
    )
    (
        full,
        parents,
        author_name,
        author_email,
        subject,
        trailer_block,
        message,
    ) = shown.split("\0")
    # Git prints every trailer as `key: value`, one to a line, whatever
    # separator the message used.
    trailers = []
    for line in trailer_block.splitlines():
        key, _, value = line.partition(":")
        trailers.append((key.strip().lower(), value.strip()))
    listing = _git.run(
        [
            "diff-tree",
            "--root",
            "--no-commit-id",
            "--name-status",
            "--no-renames",
            "-r",
            "-z",
            name,
        ],
        root,
    ).split("\0")
    return Commit(
        revision=full,
        parents=tuple(parents.split()),
        author_name=author_name,
        author_email=author_email,
        subject=subject,
        message=message.rstrip("\n"),
        trailers=tuple(trailers),
        changes=tuple(zip(listing[0::2], listing[1::2], strict=False)),
    )


def load_range(root: pathlib.Path, base: str, head: str) -> list[Commit]:
    """Reads the commits in ``base..head``, parents before children.

    Args:
        root: The repository.
        base: The commit the range starts after.
        head: The last commit of the range.

    Returns:
        The commits, merge commits included.

    Raises:
        devtools._git.GitError: If Git cannot resolve the range.
    """
    listing = _git.run(
        [
            "rev-list",
            "--reverse",
            "--topo-order",
            "--end-of-options",
            f"{base}..{head}",
        ],
        root,
    )
    return [load_commit(root, revision) for revision in listing.split()]


def _identity(value: str) -> tuple[str, str] | None:
    # `Name <e-mail>` as (name, case-folded e-mail), or None.
    found = _IDENTITY.fullmatch(value)
    if found is None:
        return None
    return found.group("name"), found.group("email").casefold()


def _is_person(identity: tuple[str, str] | None) -> bool:
    # Whether a sign-off names a person, as the module's docstring has it:
    # a name that is not a bot's, and a whole address with text on both
    # sides of its at sign that is neither a service's own nor a bot's.
    if identity is None:
        return False
    name, email = identity
    local_part = email.partition("@")[0]
    return (
        bool(name)
        and _ADDRESS.fullmatch(email) is not None
        and not name.endswith(BOT_SUFFIX)
        and not local_part.endswith(BOT_SUFFIX)
        and email not in SERVICE_EMAILS
    )


def signoff_problems(commit: Commit) -> list[str]:
    """Applies the sign-off rule of ADR 0010 to one commit.

    Args:
        commit: The commit.

    Returns:
        What is wrong; empty if the commit follows the rule.
    """
    signoffs = commit.values("Signed-off-by")
    if commit.author_email.casefold() == ASSISTANT_EMAIL:
        problems = []
        if not any(commit.values("Assisted-by")):
            problems.append(
                "is the assistant's commit and must carry an Assisted-by: "
                "trailer that names the tool"
            )
        if commit.signoff_lines:
            problems.append(
                "is the assistant's commit and must not carry Signed-off-by: "
                "(an assistant cannot make that declaration)"
            )
        return problems
    if commit.author_name.endswith(BOT_SUFFIX):
        return []
    author = (commit.author_name, commit.author_email.casefold())
    if author not in map(_identity, signoffs):
        return [
            f"must carry Signed-off-by: {commit.author_name} "
            f"<{commit.author_email}>, matching its author"
        ]
    return []


def ordered(
    commits: Sequence[Commit],
) -> Iterator[tuple[Commit | None, Commit]]:
    """Pairs each commit of a range with the commit it directly follows.

    Merge commits are left out, and stepped over when looking back: a
    commit directly follows its first parent or, if that is a merge commit,
    the first parent of the merge, and so on.

    Args:
        commits: Every commit of the range, merge commits included.

    Yields:
        ``(previous, commit)`` for each commit that is not a merge, where
        ``previous`` is ``None`` if the commit it follows is outside the
        range.
    """
    by_revision = {commit.revision: commit for commit in commits}
    for commit in commits:
        if commit.is_merge:
            continue
        previous = (
            by_revision.get(commit.parents[0]) if commit.parents else None
        )
        while previous is not None and previous.is_merge:
            previous = by_revision.get(previous.parents[0])
        yield previous, commit


def check(commits: Sequence[Commit]) -> list[str]:
    """Applies the three rules to a range of commits.

    Args:
        commits: Every commit of the range, parents before children.

    Returns:
        One message per problem, each starting with the commit it is about.
    """
    problems = []
    for previous, commit in ordered(commits):
        if commit.kind is None:
            problems.append(
                f"{commit.label}: the subject is not a Conventional Commit; "
                "write <type>[(scope)][!]: <description>, with type one of "
                f"{', '.join(TYPES)}"
            )
        if commit.needs_test and (previous is None or previous.kind != "test"):
            problems.append(
                f"{commit.label}: changes code under src/ or devtools/ but "
                "does not come directly after a test: commit"
            )
        problems.extend(
            f"{commit.label}: {problem}" for problem in signoff_problems(commit)
        )
    return problems


def _stop(signum: int, frame: types.FrameType | None) -> NoReturn:
    # A signal handler: exits with the status a shell reports for a process
    # that the signal ended. Raising, unlike dying, runs `finally` blocks.
    raise SystemExit(128 + signum)


@contextlib.contextmanager
def _stoppable() -> Iterator[None]:
    # While this is open, a signal in STOP_SIGNALS unwinds the process
    # instead of ending it where it stands, unless the process ignores it;
    # afterwards the handlers are as they were.
    previous = {}
    for signum in STOP_SIGNALS:
        if signal.getsignal(signum) is not signal.SIG_IGN:
            previous[signum] = signal.signal(signum, _stop)
    try:
        yield
    finally:
        for signum, handler in previous.items():
            # `None` stands for a handler that was not set from Python and
            # cannot be put back; the default takes its place.
            signal.signal(signum, handler or signal.SIG_DFL)


@contextlib.contextmanager
def _put_off() -> Iterator[None]:
    # While this is open, a request to stop is only noted. Afterwards each
    # signal has the handler it had before, and the first request noted is
    # raised again, so that it takes effect then as it would have: the exit
    # of `_stoppable`, KeyboardInterrupt for Ctrl-C, nothing for a signal
    # that is ignored.
    noted: list[int] = []

    def note(signum: int, frame: types.FrameType | None) -> None:
        noted.append(signum)

    previous = {
        signum: signal.signal(signum, note) for signum in _PUT_OFF_SIGNALS
    }
    try:
        yield
    finally:
        for signum, handler in previous.items():
            # `None` stands for a handler that was not set from Python and
            # cannot be put back; the default takes its place.
            signal.signal(signum, handler or signal.SIG_DFL)
        if noted:
            signal.raise_signal(noted[0])


def _end(process: subprocess.Popen[str]) -> None:
    # Asks the test command to end, waits GRACE_SECONDS for it, and then
    # kills it, which does nothing to a process that has ended. A second
    # request to stop during the wait does not skip the kill.
    process.terminate()
    try:
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(timeout=GRACE_SECONDS)
    finally:
        process.kill()


def _run_command(command: Sequence[str], cwd: pathlib.Path) -> tuple[int, str]:
    # Runs the test command in `cwd`; returns its exit status and output.
    try:
        # The command is this gate's own parameter, given by whoever runs
        # it, and is run as a list, without a shell.
        process = subprocess.Popen(  # noqa: S603
            command,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as error:
        raise ReplayError(
            f"cannot run {shlex.join(command)}: {error}"
        ) from error
    with process:
        try:
            output, _ = process.communicate()
        except BaseException:
            # A request to stop, or Ctrl-C: the command must not outlive
            # the worktree it runs in.
            _end(process)
            raise
    return process.returncode, output


def _remove_worktree(root: pathlib.Path, tree: pathlib.Path) -> None:
    # Removes the temporary worktree, also while it is locked, as Git keeps
    # it while adding it; a tree Git had not registered yet is let go.
    try:
        _git.run(["worktree", "remove", "--force", "--force", str(tree)], root)
    except _git.GitError as error:
        if "is not a working tree" not in str(error):
            raise


def _run_at(root: pathlib.Path, revision: str, command: Sequence[str]) -> int:
    # Runs `command` in a temporary worktree at `revision`, passes its
    # output on to standard error and returns its exit status. The cleanup
    # is entered before Git adds the worktree, so that a request to stop
    # while it does so is cleaned up after as well; a request to stop while
    # Git removes it waits until Git has done so.
    with (
        _stoppable(),
        tempfile.TemporaryDirectory(prefix="weightstamp-replay-") as scratch,
    ):
        tree = pathlib.Path(scratch) / "tree"
        try:
            _git.run(["worktree", "add", "--detach", str(tree), revision], root)
            status, output = _run_command(command, tree)
        finally:
            with _put_off():
                _remove_worktree(root, tree)
    sys.stderr.write(
        f"--- {shlex.join(command)} at {revision[:12]}: exit status "
        f"{status}\n{output}"
    )
    return status


def _pytest_settings(root: pathlib.Path, revision: str) -> object:
    # pytest's settings in the root pyproject.toml at `revision`: the
    # [tool.pytest] table, which holds [tool.pytest.ini_options] as well;
    # None if there are none, and the file's text if it is not TOML, so
    # that it compares equal to nothing but itself.
    if not _git.run(
        ["ls-tree", "--name-only", revision, "--", PYPROJECT], root
    ):
        return None
    text = _git.run(["cat-file", "blob", f"{revision}:{PYPROJECT}"], root)
    try:
        tool = tomllib.loads(text).get("tool")
    except tomllib.TOMLDecodeError:
        return text
    return tool.get("pytest") if isinstance(tool, dict) else None


def _changed_around_the_tests(
    root: pathlib.Path, test: Commit, commit: Commit
) -> list[str]:
    # What differs between the two commits, besides the code, that decides
    # how the tests run: files under tests/, files named in PYTEST_FILES at
    # any depth, and pytest's settings in pyproject.toml. Comparing the two
    # trees, not the code commit's own changes, takes in whatever a merge
    # between them brought.
    paths = _git.run(
        [
            "diff-tree",
            "-r",
            "--name-only",
            "--no-renames",
            "-z",
            test.revision,
            commit.revision,
        ],
        root,
    ).split("\0")
    changed = [
        path
        for path in paths
        if path.startswith(TEST_DIRECTORY)
        or posixpath.basename(path) in PYTEST_FILES
    ]
    settings_changed = PYPROJECT in paths and (
        _pytest_settings(root, test.revision)
        != _pytest_settings(root, commit.revision)
    )
    if settings_changed:
        changed.append(f"the pytest settings in {PYPROJECT}")
    return changed


def _replay_pair(
    root: pathlib.Path,
    test: Commit | None,
    commit: Commit,
    command: Sequence[str],
) -> tuple[bool, str]:
    # Whether `commit` shows red then green after `test`, and what was seen.
    if test is None or test.kind != "test":
        return False, "no test: commit comes directly before it"
    files = test.test_files
    if not files:
        return False, (
            f"the test commit {test.label} adds or changes no test file "
            f"under {TEST_DIRECTORY}"
        )
    changed = _changed_around_the_tests(root, test, commit)
    if changed:
        return False, (
            f"{', '.join(changed)} changed between the test commit "
            f"{test.label} and this commit: the code must pass the tests as "
            "they were committed, under the same pytest settings"
        )
    red = _run_at(root, test.revision, [*command, *files])
    green = _run_at(root, commit.revision, [*command, *files])
    seen = (
        f"{' '.join(files)}: exit status {red} at the test commit "
        f"{test.label}, exit status {green} at this commit"
    )
    if red == 0:
        seen += "; the tests already pass at the test commit"
    elif red not in RED_STATUSES:
        seen += (
            f"; exit status {red} at the test commit is not a failed test "
            f"run (red is exit status {_RED_STATUSES_IN_WORDS})"
        )
    if green != 0:
        seen += "; the tests do not pass at this commit"
    return red in RED_STATUSES and green == 0, seen


def replay(
    root: pathlib.Path, commits: Sequence[Commit], command: Sequence[str]
) -> tuple[list[str], bool]:
    """Replays every test-then-code pair in a range of commits.

    Args:
        root: The repository.
        commits: Every commit of the range, parents before children.
        command: The test command; the test files are appended to it.

    Returns:
        One line per ``feat`` or ``fix`` commit that changes code, and
        whether every one of them showed red then green.

    Raises:
        ReplayError: If the test command cannot be started.
        devtools._git.GitError: If a worktree cannot be made or removed.
    """
    lines = []
    passed = True
    for test, commit in ordered(commits):
        if commit.needs_test:
            shown, seen = _replay_pair(root, test, commit, command)
            verdict = "red then green" if shown else "NOT red then green"
            lines.append(f"{verdict}: {commit.label}: {seen}")
            passed = passed and shown
    return lines, passed


def merge_signoff_problem(commit: Commit) -> str | None:
    """Checks that a commit carries a person's sign-off.

    Args:
        commit: The merge commit on ``main``.

    Returns:
        ``None`` if a ``Signed-off-by:`` trailer names a person - a name
        that does not end in ``[bot]``, and an address with text on both
        sides of a single at sign and no white space that is not the
        assistant's, not GitHub's ``noreply@github.com`` and not a bot's,
        whose part before the at sign ends in ``[bot]``; otherwise what is
        wrong.
    """
    signoffs = commit.values("Signed-off-by")
    if any(map(_is_person, map(_identity, signoffs))):
        return None
    found = "; ".join(signoffs) or "none"
    return (
        f"{commit.label}: no Signed-off-by: trailer of a person (found: "
        f"{found}); a merge on main carries the sign-off of the person who "
        "merged it (ADR 0010)"
    )


def _run(
    parser: argparse.ArgumentParser, arguments: argparse.Namespace
) -> tuple[list[str], bool]:
    # The lines to print for the chosen sub-command, and whether it passed.
    if arguments.command == "merge-signoff":
        commit = load_commit(arguments.root, arguments.commit)
        problem = merge_signoff_problem(commit)
        if problem is not None:
            return [problem], False
        return [f"commits: {commit.label} carries a person's sign-off"], True
    commits = load_range(arguments.root, arguments.base, arguments.head)
    span = f"{arguments.base}..{arguments.head}"
    if arguments.command == "check":
        problems = check(commits)
        skipped = [
            f"commits: not checked: {commit.label}: a merge commit; what it "
            "changes itself is held to none of these rules"
            for commit in commits
            if commit.is_merge
        ]
        if problems:
            summary = f"commits: {len(problems)} problem(s) in {span}"
            return [*problems, *skipped, summary], False
        summary = (
            f"commits: {len(commits) - len(skipped)} commit(s) in {span} "
            "follow the subject, order and sign-off rules"
        )
        if skipped:
            summary += f"; {len(skipped)} merge commit(s) not checked"
        return [*skipped, summary], True
    if not arguments.test_command:
        parser.error("--command must not be empty")
    lines, passed = replay(arguments.root, commits, arguments.test_command)
    if not lines:
        return [
            f"commits: no feat or fix commit changes code in {span}: "
            "nothing to replay"
        ], True
    summary = (
        f"commits: {len(lines)} feat or fix commit(s) on code in {span}; "
        + ("each shows" if passed else "not every one shows")
        + " red then green"
    )
    return [*lines, summary], passed


def main(argv: Sequence[str] | None = None) -> int:
    """Runs one of the commit gates.

    Args:
        argv: Command-line arguments; ``sys.argv[1:]`` if ``None``.

    Returns:
        0 if the gate passes, 1 if it finds a problem, 2 if it could not
        run.
    """
    parser = argparse.ArgumentParser(
        prog="python -m devtools.commits",
        description=(
            "Check commits: conventional subjects, test before code, the "
            "sign-off rule; replay red then green; check a merge's sign-off."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check_parser = commands.add_parser(
        "check", help="subjects, test-before-code order and sign-off rule"
    )
    replay_parser = commands.add_parser(
        "replay", help="show each test failing, then passing at the next commit"
    )
    merge_parser = commands.add_parser(
        "merge-signoff", help="require a person's Signed-off-by on a commit"
    )
    for command in (check_parser, replay_parser, merge_parser):
        command.add_argument(
            "--root",
            type=pathlib.Path,
            default=pathlib.Path("."),
            help="repository root (default: the current directory)",
        )
    for command in (check_parser, replay_parser):
        command.add_argument(
            "--base", required=True, help="the commit the range starts after"
        )
        command.add_argument(
            "--head", required=True, help="the last commit of the range"
        )
    replay_parser.add_argument(
        "--command",
        dest="test_command",
        type=shlex.split,
        default=DEFAULT_COMMAND,
        metavar="COMMAND",
        help=(
            "the test command, to which the test files are appended; it "
            f"must exit with status {_RED_STATUSES_IN_WORDS} when a test "
            f"fails and 0 when all pass (default: {DEFAULT_COMMAND})"
        ),
    )
    merge_parser.add_argument(
        "--commit", required=True, help="the commit to check"
    )
    arguments = parser.parse_args(argv)
    try:
        lines, passed = _run(parser, arguments)
    except (_git.GitError, ReplayError) as error:
        sys.stderr.write(f"commits: {error}\n")
        return 2
    sys.stdout.write("\n".join(lines) + "\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
