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

"""Fixtures for the tests of the gates."""

import os
import pathlib

import pytest

from tests.devtools.gitrepo import GitRepo


@pytest.fixture(scope="session")
def _empty_git_config(tmp_path_factory: pytest.TempPathFactory) -> pathlib.Path:
    path = tmp_path_factory.mktemp("gitconfig") / "empty"
    path.write_text("", encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def _git_environment(
    monkeypatch: pytest.MonkeyPatch, _empty_git_config: pathlib.Path
) -> None:
    """Keeps the user's, the system's and a calling hook's Git settings out.

    Every ``GIT_*`` variable is removed - a Git hook sets several that would
    point the tests at the repository being committed to - and the global
    and system configuration files are replaced by an empty one, so that
    neither an identity nor commit signing leaks in.
    """
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(_empty_git_config))
    monkeypatch.setenv("GIT_CONFIG_SYSTEM", str(_empty_git_config))


@pytest.fixture
def repo(tmp_path: pathlib.Path) -> GitRepo:
    """An empty Git repository in a temporary directory."""
    return GitRepo(tmp_path / "repo")
