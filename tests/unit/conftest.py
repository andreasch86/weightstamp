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

"""Fixtures shared by the unit tests of the package."""

import pathlib
import tomllib

import pytest


@pytest.fixture
def notice() -> str:
    """Returns the pre-release notice of hard rule 5.

    The sentence is written out here, independently of the package, so that
    a change to the package's copy fails the tests.
    """
    return (
        "Pre-release reference implementation. Not independently audited. "
        "Not for production use. Provided as is, without warranty."
    )


@pytest.fixture
def repository_root() -> pathlib.Path:
    """Returns the root directory of the repository."""
    return pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture
def declared_version(repository_root: pathlib.Path) -> str:
    """Returns the version written in ``pyproject.toml``."""
    with (repository_root / "pyproject.toml").open("rb") as stream:
        version = tomllib.load(stream)["project"]["version"]
    assert isinstance(version, str)
    return version


@pytest.fixture(autouse=True)
def _plain_output(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fixes the width and switches colour off, so that help text compares.

    The command is also run in other processes; they inherit this
    environment.
    """
    monkeypatch.setenv("COLUMNS", "80")
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    monkeypatch.delenv("PYTHON_COLORS", raising=False)
