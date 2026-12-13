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

"""Tests for the documentation check."""

import pathlib
import runpy
import sys

import pytest

from devtools import docscheck
from tests.devtools.gitrepo import GitRepo


TRACKED = {
    "README.md",
    "LICENSE",
    "docs/plan.md",
    "docs/references.md",
    "docs/decisions/0001-tooling.md",
    "docs/a file.md",
}
TAGS = {"R-ONE", "R-TWO-2"}

REFERENCES = """\
# References

| Tag | Document | Link |
|---|---|---|
| R-ONE | The first document | <https://example.org/one> |
| R-TWO-2 † | A draft, marked | <https://example.org/two> |
|R-TIGHT|No spaces|x|

```text
| R-FENCED | An example row inside a code fence | x |
```

Mentioned in prose only: R-PROSE.
"""


def problems(text: str, source: str = "docs/plan.md") -> list[tuple[int, str]]:
    """Checks one document against the fixed set of files and tags."""
    return docscheck.check_file(source, text, TRACKED, TAGS)


def test_a_document_in_good_order_passes() -> None:
    """Links, tags, a table and a fence that are all correct pass."""
    text = """\
# Title

See [the plan](plan.md), [a record](decisions/0001-tooling.md) and
[R-ONE]; also [R-TWO-2], [R-ONE].

| A | B |
|---|:-:|
| 1 | 2 |

```python
print("[broken](nowhere.md) [R-NOT-A-TAG]")
```
"""
    assert problems(text) == []


@pytest.mark.parametrize(
    "link",
    [
        pytest.param("[plan](plan.md)", id="same directory"),
        pytest.param("[readme](../README.md)", id="parent directory"),
        pytest.param("[licence](../LICENSE)", id="file without suffix"),
        pytest.param("[records](decisions/)", id="directory, with slash"),
        pytest.param("[records](decisions)", id="directory, no slash"),
        pytest.param("[docs](.)", id="own directory"),
        pytest.param("[root](..)", id="repository root"),
        pytest.param("[root](/README.md)", id="from the root"),
        pytest.param("[part](plan.md#section-3)", id="with fragment"),
        pytest.param("[query](plan.md?plain=1)", id="with query"),
        pytest.param("[here](#section)", id="same page"),
        pytest.param("[empty]()", id="empty target"),
        pytest.param("[web](https://example.org/a.md)", id="https"),
        pytest.param("[mail](mailto:a@example.org)", id="mailto"),
        pytest.param("[net](//example.org/a.md)", id="scheme-relative"),
        pytest.param('[titled](plan.md "The plan")', id="with title"),
        pytest.param("[spaced](<a file.md>)", id="angle brackets"),
        pytest.param("[encoded](a%20file.md)", id="percent-encoded"),
        pytest.param("![image](plan.md)", id="image"),
        pytest.param(
            "[![badge (x)](https://example.org/b(x).svg)](plan.md)",
            id="badge with brackets in its address",
        ),
        pytest.param("  [label]: plan.md", id="reference definition"),
        pytest.param(
            "[label]: <https://example.org>", id="external definition"
        ),
        pytest.param("[^1]: nowhere.md is a footnote", id="footnote"),
        pytest.param("`[code](nowhere.md)`", id="code span"),
        pytest.param("``[code](nowhere.md) ` ``", id="double code span"),
        pytest.param("a ](nowhere.md without an end", id="no closing bracket"),
    ],
)
def test_links_that_resolve_or_need_no_check_pass(link: str) -> None:
    """A relative link passes if it leads to a tracked file or directory."""
    assert problems(f"{link}\n") == []


@pytest.mark.parametrize(
    ("link", "target"),
    [
        pytest.param("[gone](gone.md)", "gone.md", id="missing file"),
        pytest.param("[gone](gone.md#top)", "gone.md#top", id="with fragment"),
        pytest.param("[up](../plan.md)", "../plan.md", id="wrong directory"),
        pytest.param("[dir](decision)", "decision", id="prefix of a name"),
        pytest.param("[root](/plan.md)", "/plan.md", id="from the root"),
        pytest.param("![image](shot.png)", "shot.png", id="image"),
        pytest.param('[t](gone.md "Title")', "gone.md", id="with title"),
        pytest.param("[t]( gone.md )", "gone.md", id="with spaces around"),
        pytest.param(
            "[a](<gone file.md>)", "gone file.md", id="angle brackets"
        ),
        pytest.param("[label]: gone.md", "gone.md", id="reference definition"),
        pytest.param(
            "[![b](https://example.org/b.svg)](gone.md)", "gone.md", id="badge"
        ),
    ],
)
def test_a_broken_relative_link_fails(link: str, target: str) -> None:
    """A link to something that is not tracked is reported with its line."""
    assert problems(f"First line.\n{link}\n") == [
        (2, f"link to {target!r} does not resolve to a tracked file")
    ]


@pytest.mark.parametrize(
    "target", ["../../outside.md", "../..", "/../outside.md"]
)
def test_a_link_out_of_the_repository_fails(target: str) -> None:
    """A link may not climb above the repository root."""
    assert problems(f"[out]({target})\n") == [
        (1, f"link to {target!r} leads outside the repository")
    ]


@pytest.mark.parametrize(
    ("element", "target"),
    [
        pytest.param('<a href="gone.md">gone</a>', "gone.md", id="anchor"),
        pytest.param(
            "<img alt='x' src='shot.png'>",
            "shot.png",
            id="image, single quotes",
        ),
        pytest.param(
            '<IMG SRC = "shot.png" />', "shot.png", id="capitals and spaces"
        ),
        pytest.param("<a href=gone.md>gone</a>", "gone.md", id="no quotes"),
        pytest.param(
            '<a href="gone file.md">gone</a>', "gone file.md", id="with a space"
        ),
        pytest.param(
            '<a title="a > b" href="gone.md">gone</a>',
            "gone.md",
            id="after a quoted angle bracket",
        ),
        pytest.param(
            '<a href="x>y.md">x</a>', "x>y.md", id="angle bracket in the value"
        ),
        pytest.param(
            "<a href='#top' title=\"it's\" src=gone.md>",
            "gone.md",
            id="after quotes of both kinds",
        ),
    ],
)
def test_a_broken_link_written_as_html_fails(element: str, target: str) -> None:
    """The ``href`` and ``src`` of an HTML element are links like any other.

    An angle bracket inside a quoted value does not end the element.
    """
    assert problems(f"First line.\n{element}\n") == [
        (2, f"link to {target!r} does not resolve to a tracked file")
    ]


@pytest.mark.parametrize(
    ("text", "line"),
    [
        pytest.param('<img alt="x"\n  src="gone.md">\n', 2, id="value below"),
        pytest.param("<a\nhref=gone.md>x</a>\n", 2, id="name above"),
        pytest.param(
            'Text <img alt="a\nb"\nsrc="gone.md">\n', 3, id="value wrapped"
        ),
        pytest.param(
            'Intro.\n<img\n  alt="x" src="gone.md"\n/>\n',
            3,
            id="element over three lines",
        ),
    ],
)
def test_an_html_element_may_be_wrapped_over_lines(
    text: str, line: int
) -> None:
    """The lines of a paragraph are read as one; the value's line is named."""
    assert problems(text) == [
        (line, "link to 'gone.md' does not resolve to a tracked file")
    ]


@pytest.mark.parametrize(
    "element",
    [
        pytest.param('<a href="plan.md#part">plan</a>', id="anchor"),
        pytest.param('<img src="a file.md" alt="x">', id="with a space"),
        pytest.param('<a href="https://example.org/x.md">web</a>', id="https"),
        pytest.param('<a href="#section">here</a>', id="same page"),
        pytest.param("`<a href='nowhere.md'>`", id="code span"),
        pytest.param("The attribute href = is written so.", id="no value"),
        pytest.param('<a href="">top</a>', id="empty, double quotes"),
        pytest.param("<img src=''>", id="empty, single quotes"),
        pytest.param("<a href>x</a>", id="attribute without a value"),
        pytest.param(
            '<a title="x href=nowhere.md" href="#top">', id="inside a value"
        ),
        pytest.param(
            "<img alt='src=\"nowhere.md\"' src=plan.md>",
            id="inside a value, other quotes",
        ),
        pytest.param(
            '<img data-src="nowhere.md" src="plan.md">', id="name ends in src"
        ),
        pytest.param(
            '<a "href=nowhere.md" href="#top">', id="a quoted value on its own"
        ),
        pytest.param(
            "See <https://example.org/view?src=nowhere.md>.", id="autolink"
        ),
        pytest.param(
            "<mailto:a@example.org?href=nowhere.md>", id="autolink, mailto"
        ),
        pytest.param(
            "See <https://example.org/src=nowhere.md>.",
            id="autolink, src= in its path",
        ),
        pytest.param(
            "<https://example.org/a/href=nowhere.md>",
            id="autolink, href= after a slash",
        ),
        pytest.param("Write <a@example.org> to us.", id="e-mail autolink"),
        pytest.param("if a <b and c > d", id="comparison, not an element"),
    ],
)
def test_links_written_as_html_that_resolve_pass(element: str) -> None:
    """The same rules as for a Markdown link decide.

    An empty ``href`` or ``src`` is a link within the same page. Only the
    attributes themselves are read, not text inside a quoted value, and an
    autolink such as ``<https://...>`` is not an element.
    """
    assert problems(f"{element}\n") == []


@pytest.mark.parametrize(
    ("link", "label"),
    [
        pytest.param("[the plan][nope]", "nope", id="full reference"),
        pytest.param("[nope][]", "nope", id="collapsed reference"),
        pytest.param("![a shot][Nope  Here]", "Nope  Here", id="image"),
    ],
)
def test_a_reference_link_without_a_definition_fails(
    link: str, label: str
) -> None:
    """A label that no line of the file defines leads nowhere."""
    assert problems(f"[other]: plan.md\n\nSee {link}.\n") == [
        (3, f"link label [{label}] is not defined in this file")
    ]


@pytest.mark.parametrize(
    ("text", "line", "label"),
    [
        pytest.param("See [the\nplan][nope].\n", 1, "nope", id="full"),
        pytest.param(
            "Intro\nand [the\nplan][].\n", 2, "the plan", id="collapsed"
        ),
    ],
)
def test_a_wrapped_reference_link_is_checked(
    text: str, line: int, label: str
) -> None:
    """Link text wrapped over two lines is still one link."""
    assert problems(text) == [
        (line, f"link label [{label}] is not defined in this file")
    ]


def test_a_reference_link_with_a_definition_passes() -> None:
    """The definition may come later; case and spacing do not matter."""
    text = (
        "See [the plan][Plan], [plan][] and [a  record][the\trecord].\n"
        "\n"
        "[plan]: plan.md\n"
        "[The Record]: decisions/0001-tooling.md\n"
    )
    assert problems(text) == []


def test_links_resolve_from_the_directory_of_their_file() -> None:
    """The same link means different files in different directories."""
    assert problems("[plan](docs/plan.md)\n", source="README.md") == []
    assert problems("[plan](docs/plan.md)\n", source="docs/plan.md") != []


def test_two_links_on_one_line_are_both_checked() -> None:
    """Each link is reported, not only the first."""
    assert problems("[a](x.md) and [b](plan.md) and [c](y.md)\n") == [
        (1, "link to 'x.md' does not resolve to a tracked file"),
        (1, "link to 'y.md' does not resolve to a tracked file"),
    ]


def test_an_undefined_reference_tag_fails() -> None:
    """A tag that the references file does not define is reported."""
    text = "Known [R-ONE].\nUnknown [R-NOPE] and [R-lower], twice [R-NOPE].\n"
    assert problems(text) == [
        (2, "reference tag [R-NOPE] is not in docs/references.md"),
        (2, "reference tag [R-NOPE] is not in docs/references.md"),
        (2, "reference tag [R-lower] is not in docs/references.md"),
    ]


@pytest.mark.parametrize(
    "citation",
    [
        pytest.param("[R-NOPE, R-ONE]", id="two tags, comma"),
        pytest.param("[R-ONE,R-NOPE]", id="two tags, no space"),
        pytest.param("[R-ONE; R-NOPE]", id="two tags, semicolon"),
        pytest.param("[R-NOPE \u00a73]", id="tag and section"),
        pytest.param("[R-NOPE; p. 2]", id="tag and page"),
        pytest.param("[see R-NOPE]", id="tag after a word"),
        pytest.param("[ R-NOPE ]", id="tag with spaces around it"),
        pytest.param("[the R-NOPE entry](plan.md)", id="tag in a link text"),
        pytest.param("[R-NOPE: section 3.2]", id="tag and a colon"),
        pytest.param("[R-NOPE.]", id="tag and a full stop"),
        pytest.param("[(R-NOPE)]", id="tag in parentheses"),
        pytest.param("[R-NOPE\u00a73]", id="tag run into a section sign"),
        pytest.param("[R-ONE,R-NOPE's]", id="tag and an apostrophe"),
        pytest.param("[R-ONE/R-NOPE]", id="two tags, slash"),
        pytest.param("[R-ONE; R-TWO-2/R-NOPE p. 3]", id="slash in company"),
        pytest.param(
            "[R-NOPE, see https://example.org/x]", id="tag and a web address"
        ),
    ],
)
def test_a_tag_is_checked_wherever_it_stands_in_square_brackets(
    citation: str,
) -> None:
    """Company inside the brackets does not hide an undefined tag.

    Nor does a slash before it, as in two references cited together, or a
    web address beside it.
    """
    assert problems(f"As {citation} says.\n") == [
        (1, "reference tag [R-NOPE] is not in docs/references.md")
    ]


def test_defined_tags_pass_in_company() -> None:
    """Several tags, or a tag with a section, in one pair of brackets.

    A tag ends where its name ends: punctuation after it is not part of it.
    """
    assert problems("[R-ONE, R-TWO-2] and [R-ONE \u00a73; p. 2].\n") == []
    assert problems("[R-ONE: p. 2], [R-TWO-2.] and [(R-ONE)].\n") == []
    assert problems("[R-ONE/R-TWO-2] and [R-ONE, see https://x.org].\n") == []


@pytest.mark.parametrize(
    ("text", "line"),
    [
        pytest.param("Both say so [R-ONE,\nR-NOPE p. 3].\n", 2, id="two lines"),
        pytest.param(
            "Intro.\n\nSee [R-ONE,\n  R-TWO-2,\n  R-NOPE].\n",
            5,
            id="three lines",
        ),
        pytest.param("A [see\nR-NOPE] list.\n", 2, id="tag below the bracket"),
    ],
)
def test_a_tag_group_may_be_wrapped_over_lines(text: str, line: int) -> None:
    """The lines of a paragraph are read as one; the tag's line is named."""
    assert problems(text) == [
        (line, "reference tag [R-NOPE] is not in docs/references.md")
    ]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("A [x\n\nR-NOPE] b.\n", id="a blank line"),
        pytest.param("A [x\n   \nR-NOPE] b.\n", id="a line of spaces"),
        pytest.param("A [x\n```\ncode\n```\nR-NOPE] b.\n", id="a code fence"),
        pytest.param(
            "A [x\n| A | B |\n|---|---|\n| R-NOPE] | y |\n",
            id="text, then a table",
        ),
        pytest.param(
            "A [x\n| R-NOPE] | B |\n|---|---|\n", id="text, then a header row"
        ),
        pytest.param(
            "| A | B |\n|---|---|\n| [x | y |\nR-NOPE] b.\n",
            id="a table, then text",
        ),
        pytest.param(
            "| A | B |\n|---|---|\n| [x | y |\n| R-NOPE] | z |\n",
            id="one row, then the next",
        ),
        pytest.param(
            "A `[R-NOPE` b\nand `R-NOPE]` c.\n", id="code spans on each line"
        ),
        pytest.param('A <img alt="x"\n\nsrc="nowhere.md">\n', id="an element"),
    ],
)
def test_a_paragraph_ends_at_a_blank_line_a_fence_or_a_table_row(
    text: str,
) -> None:
    """Square brackets or an element do not run on past a paragraph."""
    assert problems(text) == []


def test_tags_and_links_inside_tables_are_checked() -> None:
    """A table row is read like any other line."""
    text = "| A | B |\n|---|---|\n| [R-NOPE] | [gone](gone.md) |\n"
    assert problems(text) == [
        (3, "link to 'gone.md' does not resolve to a tracked file"),
        (3, "reference tag [R-NOPE] is not in docs/references.md"),
    ]


def test_tags_in_code_are_not_checked() -> None:
    """A tag quoted as code is an example, not a citation."""
    text = "Write tags as `[R-EXAMPLE]`.\n\n~~~\n[R-EXAMPLE]\n~~~\n"
    assert problems(text) == []


def test_other_square_brackets_are_not_tags() -> None:
    """Only ``[R-`` followed by a name is a reference tag.

    A name inside a web address - a run of characters without white space
    that holds ``://`` - is part of the address, not a tag.
    """
    assert problems("[x] [R] [R-] [R- x] [RFC-1] [ R-ONE ]\n") == []
    assert problems("[XR-1] [a-R-NOPE] [https://example.org/R-NOPE]\n") == []
    assert problems("[see https://example.org/a/R-NOPE/b and x]\n") == []


def test_the_defined_tags_are_the_first_column_of_the_tables() -> None:
    """Tags are read from table rows, markers after them allowed."""
    assert docscheck.defined_tags(REFERENCES) == {"R-ONE", "R-TWO-2", "R-TIGHT"}


def test_no_references_file_means_no_tag_is_defined() -> None:
    """Without definitions nothing is defined."""
    assert docscheck.defined_tags("") == set()


@pytest.mark.parametrize(
    "table",
    [
        pytest.param("| A | B |\n|---|---|\n| 1 | 2 |\n", id="plain"),
        pytest.param("| A | B |\n| :-- | --: |\n", id="header only, aligned"),
        pytest.param("|A|B|\n|-|-|\n|1|2|\n", id="tight"),
        pytest.param("| A | B\n|---|---\n| 1 | 2\n", id="no closing bar"),
        pytest.param("  | A | B |\n  |---|---|\n  | 1 | 2 |\n", id="indented"),
        pytest.param(
            "| A | B |\n|---|---|\n| a \\| b | 2 |\n", id="escaped bar"
        ),
        pytest.param("| A | B |\n|---|---|\n|  |  |\n", id="empty cells"),
        pytest.param("| A |\n|---|\n| 1 |\n\nText.\n", id="followed by text"),
        pytest.param("```\n| A | B |\n| 1 |\n```\n", id="inside a fence"),
    ],
)
def test_a_regular_table_passes(table: str) -> None:
    """Every row has as many cells as the header."""
    assert problems(table) == []


def test_a_ragged_table_fails() -> None:
    """A row with more or fewer cells than the header is reported."""
    text = (
        "Intro.\n\n| A | B | C |\n|---|---|---|\n| 1 | 2 |\n| 1 | 2 | 3 | 4 |\n"
    )
    assert problems(text) == [
        (5, "table row has 2 cell(s) but the header has 3"),
        (6, "table row has 4 cell(s) but the header has 3"),
    ]


def test_a_delimiter_row_of_the_wrong_width_fails() -> None:
    """The delimiter row is held to the header's width too."""
    assert problems("| A | B |\n|---|\n| 1 | 2 |\n") == [
        (2, "table row has 1 cell(s) but the header has 2")
    ]


def test_an_unescaped_bar_in_a_cell_makes_the_row_ragged() -> None:
    """A bar inside a code span still splits the cell, as on GitHub."""
    assert problems("| A | B |\n|---|---|\n| `a | b` | 2 |\n") == [
        (3, "table row has 3 cell(s) but the header has 2")
    ]


@pytest.mark.parametrize(
    "table",
    [
        pytest.param("| A | B |\n| 1 | 2 |\n", id="rows but no delimiter"),
        pytest.param("| A | B |\n", id="header alone"),
        pytest.param("| A | B |\n|---|===|\n", id="malformed delimiter"),
        pytest.param("| A | B |\n|\n", id="empty second row"),
    ],
)
def test_a_table_without_a_delimiter_row_fails(table: str) -> None:
    """Lines that start with a bar but have no delimiter row are reported."""
    assert (1, "table has no delimiter row under its header") in problems(table)


def test_two_tables_are_checked_separately() -> None:
    """A blank line ends a table; the next one has its own header."""
    text = "| A |\n|---|\n| 1 |\n\n| A | B |\n|---|---|\n| 1 |\n"
    assert problems(text) == [
        (7, "table row has 1 cell(s) but the header has 2")
    ]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("```\ncode\n```\n", id="backticks"),
        pytest.param("~~~\ncode\n~~~\n", id="tildes"),
        pytest.param("```python\ncode\n```\n", id="with a language"),
        pytest.param("````\n```\ncode\n```\n````\n", id="longer fence around"),
        pytest.param("```\ncode\n`````\n", id="longer closing fence"),
        pytest.param("  ```\n  code\n  ```\n", id="indented"),
        pytest.param("~~~\n```\n~~~\n", id="other marker inside"),
        pytest.param("```one``` and more\n", id="code span, not a fence"),
        pytest.param("```\na\n```\n\n```\nb\n```\n", id="two fences"),
    ],
)
def test_closed_code_fences_pass(text: str) -> None:
    """A fence is closed by the same marker, at least as long, alone."""
    assert problems(text) == []


@pytest.mark.parametrize(
    ("text", "line"),
    [
        pytest.param("Text.\n\n```\ncode\n", 3, id="never closed"),
        pytest.param("```\ncode\n~~~\n", 1, id="closed by the other marker"),
        pytest.param("````\ncode\n```\n", 1, id="closing fence too short"),
        pytest.param("```\ncode\n```python\n", 1, id="closing fence with text"),
        pytest.param("```\na\n```\n\n~~~\nb\n", 5, id="second fence open"),
    ],
)
def test_an_unclosed_code_fence_fails(text: str, line: int) -> None:
    """The line that opened the fence is the one reported."""
    assert problems(text) == [(line, "code fence is never closed")]


def test_problems_come_in_line_order() -> None:
    """A table problem found late is still listed where it belongs."""
    text = "| A | B |\n|---|---|\n| 1 |\n\n[gone](gone.md)\n"
    assert [line for line, _ in problems(text)] == [3, 5]


def test_the_checked_files_are_root_and_docs_markdown(repo: GitRepo) -> None:
    """Markdown at the root and below docs/ is read; other files are not."""
    broken = "[gone](gone.md)\n"
    repo.track(
        {
            "README.md": broken,
            "SECURITY.MD": broken,
            "docs/plan.md": broken,
            "docs/decisions/0001-x.md": broken,
            "docs/notes.txt": broken,
            "src/pkg/README.md": broken,
            ".github/pull_request_template.md": broken,
            "tools/docs/x.md": broken,
        }
    )
    repo.write("docs/untracked.md", broken)
    assert [line.split(": ")[0] for line in docscheck.check(repo.root)] == [
        "README.md:1",
        "SECURITY.MD:1",
        "docs/decisions/0001-x.md:1",
        "docs/plan.md:1",
    ]


def test_links_resolve_against_tracked_files_only(repo: GitRepo) -> None:
    """A file that exists but is not tracked is not a valid target."""
    repo.track(
        {
            "README.md": "[a](docs/a.md) [b](docs/b.md) [c](src)\n",
            "docs/a.md": "a\n",
            "docs/b.md": "b\n",
            "src/pkg/x.py": "",
        }
    )
    assert docscheck.check(repo.root) == []
    repo.git("rm", "--quiet", "--cached", "docs/b.md")
    assert (repo.root / "docs" / "b.md").is_file()
    assert docscheck.check(repo.root) == [
        "README.md:1: link to 'docs/b.md' does not resolve to a tracked file"
    ]


def test_tags_are_defined_by_the_tracked_references_file(repo: GitRepo) -> None:
    """Tags come from docs/references.md; without it none is defined."""
    repo.track({"README.md": "See [R-ONE] and [R-FENCED] and [R-PROSE].\n"})
    assert docscheck.check(repo.root) == [
        "README.md:1: reference tag [R-FENCED] is not in docs/references.md",
        "README.md:1: reference tag [R-ONE] is not in docs/references.md",
        "README.md:1: reference tag [R-PROSE] is not in docs/references.md",
    ]
    repo.track({"docs/references.md": REFERENCES})
    assert docscheck.check(repo.root) == [
        "README.md:1: reference tag [R-FENCED] is not in docs/references.md",
        "README.md:1: reference tag [R-PROSE] is not in docs/references.md",
    ]


def test_a_file_that_is_not_utf8_is_reported(repo: GitRepo) -> None:
    """A document that cannot be decoded is a problem, not a crash."""
    repo.track({"README.md": "x\n", "docs/references.md": "x\n"})
    (repo.root / "README.md").write_bytes(b"\xff\xfe\n")
    (repo.root / "docs" / "references.md").write_bytes(b"\xff\xfe\n")
    assert docscheck.check(repo.root) == [
        "README.md:1: the file is not valid UTF-8",
        "docs/references.md:1: the file is not valid UTF-8",
    ]


def test_main_passes_on_documents_in_good_order(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 0 and a one-line summary."""
    repo.track({"README.md": "[docs](docs/)\n", "docs/plan.md": "# Plan\n"})
    assert docscheck.main(["--root", str(repo.root)]) == 0
    assert capsys.readouterr().out == (
        "docscheck: links, tags, tables and fences are in order\n"
    )


def test_main_fails_and_names_file_and_line(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 1, each problem as path:line: message, then a count."""
    repo.track({"README.md": "ok\n\n[gone](gone.md)\n\n```\nopen\n"})
    assert docscheck.main(["--root", str(repo.root)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "README.md:3: link to 'gone.md' does not resolve to a tracked file",
        "README.md:5: code fence is never closed",
        "docscheck: 2 problem(s)",
    ]


def test_main_cannot_run_outside_a_repository(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 2, with Git's reason on standard error."""
    assert docscheck.main(["--root", str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("docscheck: git ls-files")


def test_the_module_runs_as_a_script(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``python -m devtools.docscheck`` exits with the status of ``main``."""
    repo.track({"README.md": "[gone](gone.md)\n"})
    monkeypatch.chdir(repo.root)
    monkeypatch.setattr(sys, "argv", ["docscheck"])
    monkeypatch.delitem(sys.modules, "devtools.docscheck")
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("devtools.docscheck", run_name="__main__")
    assert raised.value.code == 1
