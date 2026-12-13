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

"""Tests of the pre-release notice (hard rule 5)."""

import pathlib

from weightstamp import _notice


def test_notice_is_word_for_word(notice: str) -> None:
    """The package's notice is the sentence of hard rule 5, exactly."""
    assert notice == _notice.NOTICE_TEXT


def test_readme_opens_with_the_notice(
    notice: str, repository_root: pathlib.Path
) -> None:
    """The README shows the same notice directly under its title."""
    readme = (repository_root / "README.md").read_text(encoding="utf-8")
    lines = [line for line in readme.splitlines() if line.strip()]
    assert lines[0] == "# weightstamp"
    assert lines[1] == f"> {notice}"
