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
"""

import os

from hypothesis import settings


_PROFILE_VARIABLE = "HYPOTHESIS_PROFILE"
_DEFAULT_PROFILE = "deterministic"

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
