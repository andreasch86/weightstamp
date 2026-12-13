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

"""Tests of the package root: its version and its typing marker."""

from importlib import resources

import weightstamp


def test_version_is_the_one_written_in_pyproject(declared_version: str) -> None:
    """The package reports the version that ``pyproject.toml`` declares."""
    assert weightstamp.__version__ == declared_version


def test_version_is_the_only_public_name() -> None:
    """The package root exports its version and nothing else."""
    assert weightstamp.__all__ == ["__version__"]


def test_package_is_marked_as_typed() -> None:
    """The package ships the ``py.typed`` marker of PEP 561."""
    marker = resources.files("weightstamp").joinpath("py.typed")
    assert marker.is_file()
