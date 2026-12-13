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

"""Configuration shared by every test in the repository.

Two Hypothesis profiles are registered here:

* ``deterministic``, the default: derandomised, so that a run on a pull
  request is reproducible and a failure is never a matter of luck;
* ``nightly``: randomised and with more examples, for the scheduled run.

The environment variable ``HYPOTHESIS_PROFILE`` selects the profile; an
unknown name stops the run. pytest's own ``--hypothesis-profile`` option
overrides the variable.

Every run must also take its settings from the repository's
``pyproject.toml``. pytest prefers a ``pytest.toml``, ``.pytest.toml``,
``pytest.ini`` or ``.pytest.ini`` to it, and one such file, even an empty
one, would drop the coverage gate and the strict options without failing a
single test (ADR 0009). So the run stops at the start, before any test is
collected, when pytest has read its settings from anywhere else. That
holds with ``--no-cov`` as well, which the replay of test commits uses:
the check is on the file pytest read, not on whether coverage is measured.
It cannot catch a settings file that also keeps this file from being
loaded, for example by moving pytest's ``--confcutdir`` below ``tests/``.
The tests of the coverage policy that list the files which must not
exist and hold the options in force are a second line, but the same file
can keep them from running, by narrowing ``testpaths`` or with ``-k`` or
``--deselect``; review is what catches such a file (ADR 0009).
"""

import os
import pathlib

from hypothesis import settings
import pytest


_PROFILE_VARIABLE = "HYPOTHESIS_PROFILE"
_DEFAULT_PROFILE = "deterministic"
_SETTINGS_FILE = pathlib.Path(__file__).resolve().parents[1] / "pyproject.toml"

settings.register_profile(
    _DEFAULT_PROFILE,
    derandomize=True,
    database=None,
    deadline=None,
    print_blob=True,
)
settings.register_profile(
    "nightly",
    derandomize=False,
    database=None,
    deadline=None,
    max_examples=1000,
    print_blob=True,
)
settings.load_profile(os.environ.get(_PROFILE_VARIABLE) or _DEFAULT_PROFILE)


def pytest_configure(config: pytest.Config) -> None:
    """Stops the run unless pytest read the repository's ``pyproject.toml``.

    The directory is compared after resolving links, the file name as it
    is, so that a ``pytest.toml`` or ``.pytest.toml`` that links to
    ``pyproject.toml`` is refused as well. Such a link named
    ``pytest.ini`` or ``.pytest.ini`` is refused before this runs, by
    pytest's own parser: ``pyproject.toml`` is not INI.
    """
    read = config.inipath
    if read is None or read.parent.resolve() / read.name != _SETTINGS_FILE:
        raise pytest.UsageError(
            f"pytest read its settings from {read or 'no file'}, not from "
            f"{_SETTINGS_FILE}; remove the other file, so that the coverage "
            "gate and the strict options in pyproject.toml apply (ADR 0009)"
        )
