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

"""weightstamp: signing and verification of machine-learning model artefacts.

Pre-release scaffold. The package holds its version, the pre-release notice
and a command line that shows both. There is no signing or verification code
yet.
"""

from importlib import metadata
from typing import Final


__all__ = ["__version__"]

# The version is written once, in pyproject.toml, and read back from the
# metadata of the installed distribution.
__version__: Final = metadata.version("weightstamp")
