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

"""Documentation check.

Over every tracked Markdown file at the repository root (``README.md`` and
the community files) and below ``docs/``:

* every relative link points at a tracked file or at a directory that holds
  one - inline links, images, reference definitions and the ``href`` and
  ``src`` attributes of HTML elements; external links and links within the
  same page, an empty ``href`` or ``src`` among them, are not followed, and
  the part after ``#`` is not checked;
* every reference-style link, ``[text][label]`` or ``[label][]``, has a
  definition of its label in the same file;
* every reference tag - ``R-`` and a name, inside square brackets, alone as
  in ``[R-...]`` or in company as in ``[R-..., R-... p. 3]`` - is defined in
  the first column of a table in ``docs/references.md``. The name ends at
  the first character that is not a letter, a digit, a hyphen or an
  underscore, so ``[R-...: section 2]`` cites ``R-...``, and tags joined
  by a slash, ``[R-.../R-...]``, are each checked. A name inside a web
  address - a run of characters without white space that holds ``://`` -
  is part of the address, not a tag;
* every table - a run of lines starting with ``|`` - has a delimiter row and
  the same number of cells in every row;
* every code fence is closed.

Text inside code fences and code spans is not read for links or tags. The
lines of a paragraph, up to a blank line or a code fence, are read as one,
so a group of tags, a reference-style link or an HTML element may be
wrapped over several lines; a problem is reported on the line where the
tag, the start of the link or the attribute's value stands. A table row is
read on its own. The attributes of an HTML element are read outside quoted
values only, and an autolink such as ``<https://...>`` is not an element.

This is a check of the forms the project's documents use, not a Markdown
parser. What it does not see:

* a table written without a leading ``|`` is not recognised as a table;
* a code fence inside a block quote is not recognised as a fence, so its
  content is read as prose and a missing closing fence is not reported;
* a shortcut reference, ``[label]`` on its own, is not checked against the
  definitions: it cannot be told from ordinary square brackets;
* an indented code block and an HTML comment are read as prose, so a link
  or a tag inside one is checked although no reader would see it;
* a code span wrapped over two lines is not recognised as one, so its
  content is read as prose;
* a heading or a list item is not told apart from the lines next to it, so
  square brackets or an HTML element left open on one of them may run on
  into the next line.

The last three err on the side of failing.

Run as ``python -m devtools.docscheck`` from the repository root.
"""

import argparse
from collections.abc import Iterable, Iterator, Sequence
import pathlib
import posixpath
import re
import sys
from typing import Final
import urllib.parse

from devtools import _git


REFERENCES: Final = "docs/references.md"

_FENCE: Final = re.compile(r"\s*(`{3,}|~{3,})(.*)")
_CODE_SPAN: Final = re.compile(r"(`+).+?\1")
_INLINE_LINK: Final = re.compile(r"\]\(")
_DEFINITION: Final = re.compile(
    r"\s{0,3}\[(?P<label>[^\]^][^\]]*)\]:\s*(?P<target>\S+)"
)
_REFERENCE: Final = re.compile(r"\[([^\[\]]+)\]\[([^\[\]]*)\]")
# An HTML element: a name that ends at white space, `/` or `>`, so that an
# autolink such as `<https://...>` or `<a@example.org>` is not one, then
# attributes up to the `>` that ends it. A quoted value is taken whole, an
# angle bracket inside it included.
_ELEMENT: Final = re.compile(
    r"""<[A-Za-z][A-Za-z0-9-]*(?=[\s/>])"""
    r"""(?P<body>(?:"[^"]*"|'[^']*'|[^"'<>])*)>"""
)
# One attribute, with or without a value, or a quoted value standing on its
# own. Taken one after another, they keep text inside a value from being
# read as an attribute.
_ATTRIBUTE: Final = re.compile(
    r"""(?P<name>[^\s"'<>/=]+)"""
    r"""(?:\s*=\s*(?P<value>"[^"]*"|'[^']*'|[^\s"'<>=`]+))?"""
    r"""|"[^"]*"|'[^']*'"""
)
_LINK_ATTRIBUTES: Final = frozenset({"href", "src"})
_BRACKETS: Final = re.compile(r"\[([^\[\]]*)\]")
# A reference tag: `R-` and a name of letters, digits, hyphens and
# underscores, not run on from a word or a hyphen. Punctuation after the
# name, such as `:` or `.`, is not part of the tag.
_TAG: Final = re.compile(r"(?<![\w-])R-[^\W_][\w-]*")
# A run of characters without white space; one that holds `://` is a web
# address, and a tag inside it is part of the address.
_WORD: Final = re.compile(r"\S+")
_TAG_DEFINITION: Final = re.compile(r"\|\s*(R-[A-Z0-9][A-Z0-9-]*)[\s|]")
_SCHEME: Final = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
_CELL_BREAK: Final = re.compile(r"(?<!\\)\|")
_DELIMITER_CELL: Final = re.compile(r"\s*:?-+:?\s*")


def _is_checked(path: str) -> bool:
    is_markdown = path.lower().endswith(".md")
    return is_markdown and ("/" not in path or path.startswith("docs/"))


def _prose_lines(lines: Sequence[str]) -> Iterator[tuple[int, str | None]]:
    """Walks a file, telling prose from fenced code.

    Yields:
        ``(number, line)`` for each line outside a code fence, and
        ``(number, None)``, once, for a fence that is still open at the end
        of the file, where ``number`` is the line that opened it.
    """
    marker = ""
    opened_at = 0
    for number, line in enumerate(lines, start=1):
        fence = _FENCE.fullmatch(line)
        if marker:
            closes = (
                fence is not None
                and fence.group(1).startswith(marker)
                and not fence.group(2).strip()
            )
            if closes:
                marker = ""
        elif fence is not None and "`" not in fence.group(2):
            marker = fence.group(1)
            opened_at = number
        else:
            yield number, line
    if marker:
        yield opened_at, None


def _targets(line: str) -> Iterator[str]:
    # The destinations of the Markdown links on one line of prose, code
    # spans removed: inline links, images and reference definitions.
    targets = []
    for found in _INLINE_LINK.finditer(line):
        depth = 1
        end = found.end()
        while depth and end < len(line):
            depth += {"(": 1, ")": -1}.get(line[end], 0)
            end += 1
        if not depth:
            targets.append(line[found.end() : end - 1])
    definition = _DEFINITION.match(line)
    if definition is not None:
        targets.append(definition.group("target"))
    for target in targets:
        target = target.strip()
        if target.startswith("<"):
            # In angle brackets, as Markdown writes a target with spaces.
            yield target[1:].partition(">")[0]
        else:
            # Without the title that may follow it.
            yield target.partition(" ")[0]


def _element_links(text: str) -> Iterator[tuple[int, str]]:
    # The `href` and `src` values of the HTML elements in a paragraph, each
    # with the offset at which it stands. An empty value is a link within
    # the same page, as in a browser.
    for element in _ELEMENT.finditer(text):
        body = element.group("body")
        for attribute in _ATTRIBUTE.finditer(body):
            name, value = attribute.group("name", "value")
            if value is None or name.casefold() not in _LINK_ATTRIBUTES:
                continue
            offset = element.start("body") + attribute.start("value")
            if value[0] in "\"'":
                value = value[1:-1]
            yield offset, value


def _tags(text: str) -> Iterator[tuple[int, str]]:
    # The reference tags in the text inside one pair of square brackets,
    # each with its offset, leaving out those inside a web address.
    for word in _WORD.finditer(text):
        if "://" not in word.group():
            for tag in _TAG.finditer(word.group()):
                yield word.start() + tag.start(), tag.group()


def _paragraphs(
    lines: Iterable[tuple[int, str]],
) -> Iterator[tuple[list[int], str]]:
    """Joins the lines of each paragraph of prose.

    A paragraph is a run of consecutive lines that ends at a blank line or
    a code fence. A table row stands alone, so nothing runs on from one row
    into the next or into the text around the table.

    Yields:
        The numbers of a paragraph's lines and its text, the lines joined
        by line breaks.
    """
    numbers: list[int] = []
    texts: list[str] = []
    for number, line in lines:
        is_row = line.lstrip().startswith("|")
        # A blank line is not kept, so the line after it does not follow on.
        joins = (
            numbers
            and number == numbers[-1] + 1
            and not is_row
            and not texts[-1].lstrip().startswith("|")
        )
        if numbers and not joins:
            yield numbers, "\n".join(texts)
            numbers, texts = [], []
        if line.strip():
            numbers.append(number)
            texts.append(line)
    if numbers:
        yield numbers, "\n".join(texts)


def _line(numbers: Sequence[int], paragraph: str, offset: int) -> int:
    # The number of the line on which `offset` of a joined paragraph falls.
    return numbers[paragraph.count("\n", 0, offset)]


def _label(text: str) -> str:
    # A link label as Markdown compares it: case and spacing do not matter.
    return " ".join(text.split()).casefold()


def _link_problem(source: str, target: str, tracked: set[str]) -> str | None:
    # None if the destination needs no check or resolves; otherwise what is
    # wrong with it.
    target = target.strip()
    path = urllib.parse.unquote(re.split(r"[#?]", target, maxsplit=1)[0])
    if not path or _SCHEME.match(target) or target.startswith("//"):
        return None
    if path.startswith("/"):
        resolved = posixpath.normpath(path.lstrip("/"))
    else:
        resolved = posixpath.normpath(
            posixpath.join(posixpath.dirname(source), path)
        )
    if resolved == ".":
        return None
    if resolved == ".." or resolved.startswith("../"):
        return f"link to {target!r} leads outside the repository"
    directory = resolved + "/"
    if resolved in tracked or any(p.startswith(directory) for p in tracked):
        return None
    return f"link to {target!r} does not resolve to a tracked file"


def _cells(row: str) -> list[str]:
    inner = row.strip()[1:]
    cells = _CELL_BREAK.split(inner)
    if not cells[-1].strip():
        cells.pop()
    return cells


def _table_problems(
    rows: Sequence[tuple[int, str]],
) -> Iterator[tuple[int, str]]:
    # `rows` is one table: consecutive lines that start with `|`.
    first, header = rows[0]
    width = len(_cells(header))
    delimiter = _cells(rows[1][1]) if len(rows) > 1 else []
    if not delimiter or not all(
        _DELIMITER_CELL.fullmatch(cell) for cell in delimiter
    ):
        yield first, "table has no delimiter row under its header"
    for number, row in rows[1:]:
        count = len(_cells(row))
        if count != width:
            yield (
                number,
                f"table row has {count} cell(s) but the header has {width}",
            )


def defined_tags(references: str) -> set[str]:
    """Collects the reference tags that ``docs/references.md`` defines.

    Args:
        references: The text of the references file.

    Returns:
        The tags found in the first column of its tables.
    """
    tags = set()
    for _, line in _prose_lines(references.splitlines()):
        found = _TAG_DEFINITION.match(line or "")
        if found is not None:
            tags.add(found.group(1))
    return tags


def check_file(
    source: str, text: str, tracked: set[str], tags: set[str]
) -> list[tuple[int, str]]:
    """Checks one Markdown file.

    Args:
        source: The file's path relative to the repository root.
        text: Its content.
        tracked: Every tracked path, for resolving links.
        tags: The reference tags that are defined.

    Returns:
        ``(line, message)`` for each problem, in line order.
    """
    problems: list[tuple[int, str]] = []
    table: list[tuple[int, str]] = []
    prose_lines = list(_prose_lines(text.splitlines()))
    labels = {
        _label(definition.group("label"))
        for definition in (
            _DEFINITION.match(line or "") for _, line in prose_lines
        )
        if definition is not None
    }
    lines = []
    for number, line in prose_lines:
        if line is None:
            problems.append((number, "code fence is never closed"))
            continue
        lines.append((number, line))
        if line.lstrip().startswith("|"):
            table.append((number, line))
        elif table:
            problems.extend(_table_problems(table))
            table = []
        for target in _targets(_CODE_SPAN.sub("", line)):
            problem = _link_problem(source, target, tracked)
            if problem is not None:
                problems.append((number, problem))
    if table:
        problems.extend(_table_problems(table))
    for numbers, paragraph in _paragraphs(lines):
        # A code span does not cross a line here, so no line is lost.
        prose = _CODE_SPAN.sub("", paragraph)
        for offset, target in _element_links(prose):
            problem = _link_problem(source, target, tracked)
            if problem is not None:
                problems.append((_line(numbers, prose, offset), problem))
        for found in _REFERENCE.finditer(prose):
            shown, label = found.groups()
            if _label(label or shown) not in labels:
                written = (label or shown).replace("\n", " ")
                problems.append(
                    (
                        _line(numbers, prose, found.start()),
                        f"link label [{written}] is not defined in this file",
                    )
                )
        for group in _BRACKETS.finditer(prose):
            for offset, tag in _tags(group.group(1)):
                if tag not in tags:
                    problems.append(
                        (
                            _line(numbers, prose, group.start(1) + offset),
                            f"reference tag [{tag}] is not in {REFERENCES}",
                        )
                    )
    return sorted(problems)


def check(root: pathlib.Path) -> list[str]:
    """Checks the Markdown files at the root and below ``docs/``.

    Args:
        root: The repository root.

    Returns:
        One message per problem, each starting ``path:line:``.

    Raises:
        devtools._git.GitError: If ``root`` is not a Git working tree.
    """
    tracked = _git.tracked_files(root)
    problems = []
    texts = {}
    for path in filter(_is_checked, tracked):
        try:
            texts[path] = (root / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            problems.append(f"{path}:1: the file is not valid UTF-8")
    tags = defined_tags(texts.get(REFERENCES, ""))
    for path, text in texts.items():
        problems.extend(
            f"{path}:{line}: {message}"
            for line, message in check_file(path, text, set(tracked), tags)
        )
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the documentation check.

    Args:
        argv: Command-line arguments; ``sys.argv[1:]`` if ``None``.

    Returns:
        0 if the documents pass, 1 if any problem is found, 2 if the check
        could not run.
    """
    parser = argparse.ArgumentParser(
        prog="python -m devtools.docscheck",
        description=(
            "Check relative links, reference tags, tables and code fences "
            "in the Markdown files at the root and below docs/."
        ),
    )
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=pathlib.Path("."),
        help="repository root (default: the current directory)",
    )
    arguments = parser.parse_args(argv)
    try:
        problems = check(arguments.root)
    except _git.GitError as error:
        sys.stderr.write(f"docscheck: {error}\n")
        return 2
    for problem in problems:
        sys.stdout.write(f"{problem}\n")
    if problems:
        sys.stdout.write(f"docscheck: {len(problems)} problem(s)\n")
        return 1
    sys.stdout.write("docscheck: links, tags, tables and fences are in order\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
