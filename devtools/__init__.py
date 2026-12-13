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

"""Development-only quality gates for weightstamp.

This package is not part of the distributed wheel. Each module is one gate,
run as ``python -m devtools.<module>`` from the repository root, and uses
the standard library only:

* ``licences`` - the licence gate and the generator of
  ``THIRD_PARTY_NOTICES.md`` (ADR 0004);
* ``headers`` - the licence-header check (ADR 0004);
* ``wording`` - the forbidden-claims check (hard rule 4);
* ``docscheck`` - relative links, reference tags, tables and code fences;
* ``commits`` - conventional commits, test-before-code order, the sign-off
  rule and the red-then-green replay (ADR 0010).

Every gate returns 0 when it passes, 1 when it finds a problem and 2 when it
could not run (for example, when Git or an input file is missing).
"""
