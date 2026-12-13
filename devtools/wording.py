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

"""Forbidden-claims check (hard rule 4).

Tracked text files - those with a suffix in ``SUFFIXES``, and the files
named in ``NAMES`` - must not use the words in ``FORBIDDEN_WORDS``: each one
claims an outside assessment, or an absolute property, that this project
does not have. Matching ignores case and takes whole words only: a word
run together with other letters or digits is not a use. An underscore is
not a letter here, so ``_word_``, which Markdown shows as emphasis, and an
identifier such as ``is_word`` are both uses. The words written with a
hyphen are matched however their halves are joined: by any hyphen or dash,
by an underscore, by white space, by at most one line break, or by
nothing. Halves with a blank line between them are not a use: they stand
in different paragraphs. An honest phrase in which the two halves happen to
stand side by side, the second as a noun of its own, is read as the word
all the same, and has to be reworded.

Characters that show nothing - every character Unicode calls
default-ignorable, among them the soft hyphen, the zero-width space,
non-joiner and joiner, the word joiner, the zero-width no-break space, the
marks and controls of text direction and the variation selectors - are
removed before matching, from the files and from the allow-list alike, so
none of them can hide a word. A message quotes the word as a reader sees
it, and gives the line it starts on. A character reference that Markdown
turns into one of them, such as ``&shy;``, is not decoded: the file is
read as it is written, where the reference stands in plain sight, not as
a Markdown viewer shows it.

A use is excused only if ``wording-allow.toml`` lists it: the path (or a
glob pattern over paths) and the exact sentence or line fragment around the
word. Runs of white space in a fragment match any white space in the file,
so a sentence may be listed even where the file wraps it over two lines.
Listing every disclaimer keeps the gate strict in both directions:

* a new use that is not listed fails;
* an entry that no longer excuses anything fails, so the list cannot rot;
* an entry that is a bare word, with nothing around it, is refused.

The allow-list itself is not scanned: it has to quote what it excuses.

Run as ``python -m devtools.wording`` from the repository root.
"""

import argparse
from collections.abc import Sequence
import dataclasses
import fnmatch
import pathlib
import re
import sys
import tomllib
from typing import Final

from devtools import _git


FORBIDDEN_WORDS: Final = (
    "certified",
    "compliant",
    "compliance",
    "validated",
    "audited",
    "quantum-proof",
    "future-proof",
    "unbreakable",
    "military-grade",
)

SUFFIXES: Final = (
    ".md",
    ".py",
    ".toml",
    ".yml",
    ".yaml",
    ".cff",
    ".sh",
    ".txt",
)

# Text files without a suffix, by their path from the repository root.
NAMES: Final = ("NOTICE",)

ALLOW_FILE: Final = "wording-allow.toml"

# A letter or a digit in any script, but not the underscore.
_LETTER: Final = r"[^\W_]"

# Characters that show nothing where they stand: those with Unicode's
# property Default_Ignorable_Code_Point, which a program shows nothing for
# unless it supports them, as DerivedCoreProperties.txt of Unicode 15.0
# lists them. Among them are the soft hyphen, the zero-width characters,
# the marks and controls of text direction, the word joiner and the
# invisible operators, the variation selectors, the Hangul fillers, the
# zero-width no-break space (a byte-order mark at the start of a file), the
# tag characters, and code points kept for more of the kind. They are
# removed from the files and from the allow-list's fragments before
# anything is matched. None of them is a line break, so the line numbers
# stay as they were.
_IGNORABLE: Final = (
    (0x00AD, 0x00AD),
    (0x034F, 0x034F),
    (0x061C, 0x061C),
    (0x115F, 0x1160),
    (0x17B4, 0x17B5),
    (0x180B, 0x180F),
    (0x200B, 0x200F),
    (0x202A, 0x202E),
    (0x2060, 0x206F),
    (0x3164, 0x3164),
    (0xFE00, 0xFE0F),
    (0xFEFF, 0xFEFF),
    (0xFFA0, 0xFFA0),
    (0xFFF0, 0xFFF8),
    (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
)
_INVISIBLE: Final = dict.fromkeys(
    code for first, last in _IGNORABLE for code in range(first, last + 1)
)

# What may stand where a forbidden word has its hyphen: the hyphen-minus,
# the underscore, the Armenian hyphen, the hyphens and dashes U+2010 to
# U+2015, the minus sign, the small and the fullwidth hyphen-minus, and
# white space other than a line break, in any number, or nothing at all;
# and at most one line break among them. A second line break would put a
# blank line between the halves, which ends a paragraph, so they are not a
# use. `[^\S\r\n]` keeps the non-breaking space and the other spaces of
# Unicode, which `[ \t]` would lose.
_JOINER: Final = r"(?:[^\S\r\n]|[\-_\u058a\u2010-\u2015\u2212\ufe63\uff0d])*"
_JOINT: Final = rf"{_JOINER}(?:\r?\n{_JOINER})?"

_FORBIDDEN: Final = re.compile(
    rf"(?<!{_LETTER})(?:"
    + "|".join(
        _JOINT.join(re.escape(half) for half in word.split("-"))
        for word in FORBIDDEN_WORDS
    )
    + rf")(?!{_LETTER})",
    re.IGNORECASE,
)

_ENTRY_KEYS: Final = frozenset({"path", "text", "reason"})

_ENTRY_HEADER: Final = re.compile(r"\s*\[\[\s*allow\s*\]\]")


class AllowListError(Exception):
    """The allow-list cannot be read or breaks its own rules."""


@dataclasses.dataclass(frozen=True)
class Allowance:
    """One entry of the allow-list.

    Attributes:
        line: The line of the allow-list on which the entry starts.
        path: A repository path, or a glob pattern over paths in which
            ``*`` also matches ``/``.
        text: The exact sentence or line fragment that is excused.
        reason: Why the fragment is not a claim.
        pattern: ``text`` as a regular expression in which any run of white
            space matches any run of white space.
    """

    line: int
    path: str
    text: str
    reason: str
    pattern: re.Pattern[str]


def _fragment_pattern(text: str) -> re.Pattern[str]:
    words = text.split()
    before = r"(?<!\w)" if re.match(r"\w", words[0]) else ""
    after = r"(?!\w)" if re.search(r"\w$", words[-1]) else ""
    body = r"\s+".join(re.escape(word) for word in words)
    return re.compile(before + body + after)


def _is_fragment_around_a_word(text: str) -> bool:
    # True if the text holds a forbidden word and other words as well.
    remainder, count = _FORBIDDEN.subn(" ", text)
    return count > 0 and re.search(_LETTER, remainder) is not None


def _entry_lines(raw: str, count: int) -> list[int]:
    # Where each `[[allow]]` table starts, or line 1 for all of them if the
    # file is written in a form this simple scan does not follow.
    lines = [
        number
        for number, line in enumerate(raw.splitlines(), start=1)
        if _ENTRY_HEADER.match(line)
    ]
    return lines if len(lines) == count else [1] * count


def load_allowances(allow_file: pathlib.Path) -> list[Allowance]:
    """Reads and checks the allow-list.

    Args:
        allow_file: Path of the TOML file. It holds ``[[allow]]`` tables,
            each with exactly the keys ``path``, ``text`` and ``reason``.

    Returns:
        The entries, in file order.

    Raises:
        AllowListError: If the file cannot be read, is not TOML of that
            shape, or an entry is not a fragment around a forbidden word.
    """
    try:
        raw = allow_file.read_text(encoding="utf-8")
        document = tomllib.loads(raw)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise AllowListError(
            f"{allow_file}: cannot be read: {error}"
        ) from error
    entries = document.get("allow", [])
    if set(document) - {"allow"} or not isinstance(entries, list):
        raise AllowListError(
            f"{allow_file}: the only top-level key is the list of "
            "[[allow]] tables"
        )
    lines = _entry_lines(raw, len(entries))
    allowances = []
    for line, entry in zip(lines, entries, strict=True):
        where = f"{allow_file}:{line}"
        if (
            not isinstance(entry, dict)
            or set(entry) != _ENTRY_KEYS
            or not all(isinstance(v, str) and v.strip() for v in entry.values())
        ):
            raise AllowListError(
                f"{where}: an entry needs exactly the keys path, text and "
                "reason, each a non-empty string"
            )
        visible = entry["text"].translate(_INVISIBLE)
        if not _is_fragment_around_a_word(visible):
            raise AllowListError(
                f"{where}: the text must be the sentence or line fragment "
                "around a forbidden word, not a bare word and not text "
                "without one"
            )
        allowances.append(
            Allowance(
                line=line,
                path=entry["path"],
                text=entry["text"],
                reason=entry["reason"],
                pattern=_fragment_pattern(visible),
            )
        )
    return allowances


def _inside(root: pathlib.Path, file: pathlib.Path) -> str | None:
    # The path of `file` relative to `root`, or None if it lies outside.
    try:
        return file.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def check(root: pathlib.Path, allow_file: pathlib.Path) -> list[str]:
    """Checks every tracked text file below ``root``.

    Args:
        root: The repository root.
        allow_file: The allow-list; it is not scanned itself.

    Returns:
        One message per unlisted use and per entry that excuses nothing,
        each starting ``path:line:``.

    Raises:
        AllowListError: If the allow-list is unusable.
        devtools._git.GitError: If ``root`` is not a Git working tree.
    """
    allowances = load_allowances(allow_file)
    skipped = _inside(root, allow_file)
    problems = []
    used = set()
    for path in _git.tracked_files(root):
        is_text = path.lower().endswith(SUFFIXES) or path in NAMES
        if not is_text or path == skipped:
            continue
        try:
            raw = (root / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            problems.append(f"{path}:1: the file is not valid UTF-8")
            continue
        text = raw.translate(_INVISIBLE)
        excused = [
            (match.start(), match.end(), allowance)
            for allowance in allowances
            if fnmatch.fnmatchcase(path, allowance.path)
            for match in allowance.pattern.finditer(text)
        ]
        for use in _FORBIDDEN.finditer(text):
            covering = [
                allowance
                for start, end, allowance in excused
                if start <= use.start() and use.end() <= end
            ]
            used.update(covering)
            if not covering:
                line = text.count("\n", 0, use.start()) + 1
                written = " ".join(use.group().split())
                problems.append(
                    f'{path}:{line}: "{written}" is a claim this '
                    "project does not make; reword it, or, if it is a "
                    f"disclaimer, list its sentence in {ALLOW_FILE}"
                )
    for allowance in allowances:
        if allowance not in used:
            problems.append(
                f"{allow_file}:{allowance.line}: this entry excuses "
                f"nothing: no file matching {allowance.path!r} has a "
                f"forbidden word inside {allowance.text!r}; remove it"
            )
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the forbidden-claims check.

    Args:
        argv: Command-line arguments; ``sys.argv[1:]`` if ``None``.

    Returns:
        0 if every use is listed and every entry is in use, 1 otherwise,
        2 if the check could not run.
    """
    parser = argparse.ArgumentParser(
        prog="python -m devtools.wording",
        description=(
            "Fail on words that claim an assessment or an absolute "
            "property, unless the allow-list names the exact sentence."
        ),
    )
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=pathlib.Path("."),
        help="repository root (default: the current directory)",
    )
    parser.add_argument(
        "--allow",
        type=pathlib.Path,
        default=None,
        help=f"the allow-list (default: {ALLOW_FILE} in the root)",
    )
    arguments = parser.parse_args(argv)
    allow_file = arguments.allow or arguments.root / ALLOW_FILE
    try:
        problems = check(arguments.root, allow_file)
    except (AllowListError, _git.GitError) as error:
        sys.stderr.write(f"wording: {error}\n")
        return 2
    for problem in problems:
        sys.stdout.write(f"{problem}\n")
    if problems:
        sys.stdout.write(f"wording: {len(problems)} problem(s)\n")
        return 1
    sys.stdout.write("wording: no unlisted claim, no unused entry\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
