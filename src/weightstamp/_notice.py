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

"""The pre-release notice.

The same sentence opens the README and the command-line help. Its wording is
fixed by the project's hard rule 5 and is tested word for word; change it
nowhere without the owner's ruling.
"""

from typing import Final


NOTICE_TEXT: Final = (
    "Pre-release reference implementation. Not independently audited. "
    "Not for production use. Provided as is, without warranty."
)
