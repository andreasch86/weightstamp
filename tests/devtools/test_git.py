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

"""Tests for the gates' wrapper around the Git command line."""

from collections.abc import Sequence
import pathlib
import shutil
import subprocess
from typing import Any

import pytest

from devtools import _git
from tests.devtools.gitrepo import GitRepo


def test_run_returns_standard_output(tmp_path: pathlib.Path) -> None:
    """A successful command returns what Git printed."""
    assert _git.run(["--version"], tmp_path).startswith("git version")


def test_run_raises_on_a_failing_command(tmp_path: pathlib.Path) -> None:
    """A non-zero exit status becomes an error that quotes Git."""
    with pytest.raises(_git.GitError, match="rev-parse HEAD failed"):
        _git.run(["rev-parse", "HEAD"], tmp_path)


def test_run_reads_git_in_the_c_locale(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Git runs in the C locale, so that its messages are in English.

    Git translates its messages into the user's language where its
    translations are installed, and a gate that looks for one of them, as
    the replay does when it removes a worktree, would not find it. The
    rest of the environment is passed on as it is.
    """
    environments: list[dict[str, str]] = []
    real = subprocess.run

    def run(command: Sequence[str], **options: Any) -> Any:
        environments.append(options.get("env") or {})
        return real(command, **options)

    monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
    monkeypatch.setenv("LANGUAGE", "de")
    monkeypatch.setenv("WEIGHTSTAMP_TEST_VARIABLE", "passed on")
    monkeypatch.setattr(subprocess, "run", run)
    assert _git.run(["--version"], tmp_path).startswith("git version")
    [environment] = environments
    assert environment["LC_ALL"] == "C"
    assert environment["LANGUAGE"] == ""
    assert environment["WEIGHTSTAMP_TEST_VARIABLE"] == "passed on"


def test_run_raises_when_git_is_missing(
    tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without Git on PATH the error says so."""
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(_git.GitError, match="not found on PATH"):
        _git.run(["--version"], tmp_path)


def test_run_raises_when_the_directory_is_missing(
    tmp_path: pathlib.Path,
) -> None:
    """A working directory that does not exist is an error, not a crash."""
    with pytest.raises(_git.GitError, match="could not be started"):
        _git.run(["--version"], tmp_path / "missing")


def test_tracked_files_are_listed_sorted_with_forward_slashes(
    repo: GitRepo,
) -> None:
    """Staged and committed files are tracked; untracked ones are not."""
    repo.commit("docs: add b", {"b.txt": "b\n"})
    repo.track({"docs/a file.md": "a\n"})
    (repo.root / "untracked.txt").write_text("u\n", encoding="utf-8")
    assert _git.tracked_files(repo.root) == ["b.txt", "docs/a file.md"]


def test_tracked_files_leave_out_what_is_gone_from_the_working_tree(
    repo: GitRepo,
) -> None:
    """A file deleted but still in the index has nothing to check."""
    repo.track({"kept.txt": "k\n", "gone.txt": "g\n"})
    (repo.root / "gone.txt").unlink()
    assert _git.tracked_files(repo.root) == ["kept.txt"]


def test_tracked_files_need_a_repository(tmp_path: pathlib.Path) -> None:
    """Outside a working tree the listing fails with Git's own message."""
    with pytest.raises(_git.GitError, match="ls-files"):
        _git.tracked_files(tmp_path)


def test_the_repository_format_does_not_matter(tmp_path: pathlib.Path) -> None:
    """The helper works on SHA-1 and on SHA-256 repositories alike."""
    lengths = set()
    for object_format in ("sha1", "sha256"):
        made = GitRepo(tmp_path / object_format, object_format)
        lengths.add(len(made.commit("docs: add a", {"a.txt": "a\n"})))
        assert _git.tracked_files(made.root) == ["a.txt"]
    assert len(lengths) == 2
