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

"""The ``weightstamp`` command.

It has no sub-commands yet. It shows the pre-release notice and reports the
version.
"""

import argparse
from collections.abc import Sequence

import weightstamp
from weightstamp import _notice


_PROGRAM: str = "weightstamp"

# The notice is the first line of the description. The parser prints the
# description as written, so the sentence stays on one line whatever the
# width of the terminal.
_DESCRIPTION: str = (
    f"{_notice.NOTICE_TEXT}\n"
    "\n"
    "No commands are available yet. This pre-release shows this notice and\n"
    "reports its version."
)


def build_parser() -> argparse.ArgumentParser:
    """Builds the argument parser of the command.

    Returns:
        The parser. Its description opens with the pre-release notice.
    """
    parser = argparse.ArgumentParser(
        prog=_PROGRAM,
        description=_DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {weightstamp.__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the command.

    Called without arguments, the command prints its help, which opens with
    the pre-release notice.

    Args:
        argv: The arguments, without the program name. ``None`` takes them
            from ``sys.argv``.

    Returns:
        The exit status, 0.

    Raises:
        SystemExit: By ``argparse``: with status 0 after ``--help`` or
            ``--version`` has printed its text, and with status 2 after a
            usage error.
    """
    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 0
