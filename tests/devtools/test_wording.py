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

"""Tests for the forbidden-claims check.

Apart from the one test that pins the list, the forbidden words are taken
from the gate itself rather than written out, so that this file needs a
single entry in the project's own allow-list.
"""

from collections.abc import Sequence
import pathlib
import runpy
import sys

import pytest

from devtools import wording
from tests.devtools.gitrepo import GitRepo


WORD = wording.FORBIDDEN_WORDS[4]
OTHER = wording.FORBIDDEN_WORDS[0]
DISCLAIMER = f"Not independently {WORD}."
ALLOW = wording.ALLOW_FILE
HYPHENATED = [word for word in wording.FORBIDDEN_WORDS if "-" in word]


def entry(path: str, text: str, reason: str = "a disclaimer") -> str:
    """Writes one ``[[allow]]`` table."""
    return (
        "[[allow]]\n"
        f"path = '{path}'\n"
        f"text = '''{text}'''\n"
        f"reason = '{reason}'\n\n"
    )


def check(repo: GitRepo, files: dict[str, str], *entries: str) -> list[str]:
    """Tracks the files and an allow-list, then runs the check."""
    repo.track({**files, ALLOW: "".join(entries)})
    return wording.check(repo.root, repo.root / ALLOW)


def uses(problems: Sequence[str]) -> list[str]:
    """Reduces each message to its ``path:line`` and the word it quotes."""
    return [problem.split(" is a claim")[0] for problem in problems]


def test_the_forbidden_words_are_the_ones_the_brief_lists() -> None:
    """The list itself is pinned: nine words, no more and no fewer."""
    assert wording.FORBIDDEN_WORDS == (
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


def test_the_text_file_types_are_the_ones_the_brief_lists() -> None:
    """Eight kinds of tracked text file are read."""
    assert wording.SUFFIXES == (
        ".md",
        ".py",
        ".toml",
        ".yml",
        ".yaml",
        ".cff",
        ".sh",
        ".txt",
    )


@pytest.mark.parametrize("word", wording.FORBIDDEN_WORDS)
def test_each_word_fails_in_any_letter_case(repo: GitRepo, word: str) -> None:
    """Every word on the list is caught, whatever its capitals."""
    text = f"It is {word}.\nIt is {word.upper()}.\nIt is {word.title()}.\n"
    assert uses(check(repo, {"doc.md": text})) == [
        f'doc.md:1: "{word}"',
        f'doc.md:2: "{word.upper()}"',
        f'doc.md:3: "{word.title()}"',
    ]


@pytest.mark.parametrize("suffix", wording.SUFFIXES)
def test_each_kind_of_text_file_is_read(repo: GitRepo, suffix: str) -> None:
    """A use is caught in every listed file type, capitals in the suffix too."""
    files = {f"a{suffix}": f"{WORD}\n", f"b{suffix.upper()}": f"{WORD}\n"}
    assert uses(check(repo, files)) == [
        f'a{suffix}:1: "{WORD}"',
        f'b{suffix.upper()}:1: "{WORD}"',
    ]


def test_the_notice_file_is_read_by_name(repo: GitRepo) -> None:
    """``NOTICE`` has no suffix, but it is prose that ships in the wheel.

    Only the project's own file at the root is meant: a file of that name
    further down belongs to whatever was copied there.
    """
    assert wording.NAMES == ("NOTICE",)
    files = {
        "NOTICE": f"{WORD}\n",
        "NOTICES": f"{WORD}\n",
        "tests/vectors/source/NOTICE": f"{WORD}\n",
    }
    assert uses(check(repo, files)) == [f'NOTICE:1: "{WORD}"']


def test_other_files_and_untracked_files_are_not_read(repo: GitRepo) -> None:
    """Only tracked files of the listed types are in scope."""
    files = {"data.json": f'"{WORD}"\n', "LICENSE": f"{WORD}\n"}
    assert check(repo, files) == []
    repo.write("untracked.md", f"{WORD}\n")
    assert wording.check(repo.root, repo.root / ALLOW) == []


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(f"un{WORD}", id="longer word, prefix"),
        pytest.param(f"{WORD}ness", id="longer word, suffix"),
        pytest.param(f"\u00e9{WORD}", id="letter outside ASCII before"),
        pytest.param(f"is{WORD.title()}", id="camel case"),
        pytest.param(f"2{WORD}", id="digit prefix"),
        pytest.param(f"{WORD}2", id="digit suffix"),
        pytest.param(f"un\u200b{WORD}", id="prefix behind a zero-width space"),
        pytest.param(f"{WORD}\u2060ness", id="suffix behind a word joiner"),
    ],
)
def test_only_whole_words_count(repo: GitRepo, text: str) -> None:
    """A word run together with letters or digits is not a use.

    An invisible character between them does not part them: a reader sees
    one longer word.
    """
    assert check(repo, {"doc.md": text + "\n"}) == []


# One of each range of characters that show nothing, as Unicode lists them,
# and a few more from the ranges most likely to be met.
INVISIBLE = [
    pytest.param("\u00ad", id="a soft hyphen"),
    pytest.param("\u034f", id="the combining grapheme joiner"),
    pytest.param("\u061c", id="the Arabic letter mark"),
    pytest.param("\u115f", id="a Hangul choseong filler"),
    pytest.param("\u17b4", id="a Khmer inherent vowel"),
    pytest.param("\u180e", id="the Mongolian vowel separator"),
    pytest.param("\u200b", id="a zero-width space"),
    pytest.param("\u200c", id="a zero-width non-joiner"),
    pytest.param("\u200d", id="a zero-width joiner"),
    pytest.param("\u200e", id="a left-to-right mark"),
    pytest.param("\u202a", id="a left-to-right embedding"),
    pytest.param("\u2060", id="a word joiner"),
    pytest.param("\u2061", id="a function application"),
    pytest.param("\u2066", id="a left-to-right isolate"),
    pytest.param("\u3164", id="the Hangul filler"),
    pytest.param("\ufe0f", id="a variation selector"),
    pytest.param("\ufeff", id="a zero-width no-break space"),
    pytest.param("\uffa0", id="the halfwidth Hangul filler"),
    pytest.param("\ufff0", id="a code point kept for more of them"),
    pytest.param("\U0001bca0", id="a shorthand format control"),
    pytest.param("\U0001d173", id="a musical format control"),
    pytest.param("\U000e0020", id="a tag character"),
    pytest.param("\U000e0100", id="a supplementary variation selector"),
]


def test_the_characters_that_show_nothing_are_unicodes_own_list() -> None:
    """They are every character Unicode calls default-ignorable.

    Unicode gives the property Default_Ignorable_Code_Point to the
    characters that a program shows nothing for unless it supports them:
    format controls, variation selectors, fillers, tag characters and code
    points kept for more of the kind. The ranges are written out here as
    Unicode 15.0 lists them, so that a range dropped from the gate fails.
    """
    ranges = [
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
    ]
    expected = [
        code for first, last in ranges for code in range(first, last + 1)
    ]
    removed = wording._INVISIBLE
    assert removed == dict.fromkeys(expected)


@pytest.mark.parametrize("invisible", INVISIBLE)
def test_an_invisible_character_does_not_hide_a_word(
    repo: GitRepo, invisible: str
) -> None:
    """Characters that show nothing are removed before the words are sought.

    A word with one inside it, or with one before or after it, is the word
    a reader sees, and the message quotes it as the reader sees it.
    """
    inside = WORD[:3] + invisible + WORD[3:]
    text = f"It is {inside}.\n{invisible}{WORD}{invisible} too.\n"
    assert uses(check(repo, {"doc.md": text})) == [
        f'doc.md:1: "{WORD}"',
        f'doc.md:2: "{WORD}"',
    ]


def test_invisible_characters_do_not_move_the_line_of_a_use(
    repo: GitRepo,
) -> None:
    """Removing them takes no line break away, so the line is still right."""
    text = (
        "\ufeffOne.\n"
        "\u200b\u200c\u200d\n"
        "\u2060\n"
        f"It is {WORD[:2]}\u00ad{WORD[2:]}.\n"
    )
    assert uses(check(repo, {"doc.md": text})) == [f'doc.md:4: "{WORD}"']


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(f"FIPS-{WORD}", id="hyphen before"),
        pytest.param(f"{WORD}-by-nobody", id="hyphen after"),
        pytest.param(f'"{WORD}"', id="quoted"),
        pytest.param(f"*{WORD}*,", id="emphasised"),
        pytest.param(f"_{WORD}_", id="emphasised with underscores"),
        pytest.param(f"__{WORD}__", id="strong, with underscores"),
        pytest.param(f"is_{WORD}", id="identifier, last part"),
        pytest.param(f"{WORD}_by = 1", id="identifier, first part"),
        pytest.param(f"({WORD})", id="bracketed"),
    ],
)
def test_punctuation_does_not_hide_a_word(repo: GitRepo, text: str) -> None:
    """A word joined by a hyphen or an underscore, or wrapped, is a use.

    An underscore is not a letter: Markdown reads ``_word_`` as emphasis,
    and an identifier written with underscores says the word all the same.
    """
    assert uses(check(repo, {"doc.md": text + "\n"})) == [f'doc.md:1: "{WORD}"']


def test_three_of_the_words_are_written_with_a_hyphen() -> None:
    """The cases below run over each of them."""
    assert len(HYPHENATED) == 3


@pytest.mark.parametrize("word", HYPHENATED)
@pytest.mark.parametrize(
    ("joint", "shown"),
    [
        pytest.param(" ", " ", id="a space"),
        pytest.param("", "", id="nothing"),
        pytest.param(" - ", " - ", id="a spaced hyphen"),
        pytest.param("\t", " ", id="a tab"),
        pytest.param("\u00a0", " ", id="a non-breaking space"),
        pytest.param("_", "_", id="an underscore"),
        pytest.param("\u2010", "\u2010", id="the hyphen U+2010"),
        pytest.param("\u2011", "\u2011", id="a non-breaking hyphen"),
        pytest.param("\u2012", "\u2012", id="a figure dash"),
        pytest.param("\u2013", "\u2013", id="an en dash"),
        pytest.param("\u2014", "\u2014", id="an em dash"),
        pytest.param("\u2015", "\u2015", id="a horizontal bar"),
        pytest.param("\u2212", "\u2212", id="a minus sign"),
        pytest.param("\u058a", "\u058a", id="the Armenian hyphen"),
        pytest.param("\ufe63", "\ufe63", id="a small hyphen-minus"),
        pytest.param("\uff0d", "\uff0d", id="a fullwidth hyphen-minus"),
        *(
            pytest.param(invisible.values[0], "", id=invisible.id)
            for invisible in INVISIBLE
        ),
    ],
)
def test_a_hyphenated_word_is_a_use_however_it_is_joined(
    repo: GitRepo, word: str, joint: str, shown: str
) -> None:
    """A space, no hyphen at all or another dash make the same claim.

    So does an underscore, as in an identifier, and a joint a reader cannot
    see. The message quotes the word as a reader sees it: white space as
    one space, invisible characters left out.
    """
    first, second = word.upper().split("-")
    problems = check(repo, {"doc.md": f"It is {first}{joint}{second}.\n"})
    assert uses(problems) == [f'doc.md:1: "{first}{shown}{second}"']


@pytest.mark.parametrize("word", HYPHENATED)
@pytest.mark.parametrize(
    "text",
    [
        pytest.param("is_{first}_{second} = True", id="identifier"),
        pytest.param("{FIRST}_{SECOND} = 1", id="constant"),
        pytest.param("__{first}__-{second}", id="emphasis on one half"),
    ],
)
def test_a_hyphenated_word_in_an_identifier_is_a_use(
    repo: GitRepo, word: str, text: str
) -> None:
    """An underscore joins the halves as a hyphen would."""
    first, second = word.split("-")
    written = text.format(
        first=first, second=second, FIRST=first.upper(), SECOND=second.upper()
    )
    assert len(uses(check(repo, {"probe.py": written + "\n"}))) == 1


@pytest.mark.parametrize("word", HYPHENATED)
def test_a_hyphenated_word_wrapped_over_two_lines_is_a_use(
    repo: GitRepo, word: str
) -> None:
    """A line break at the hyphen, or in its place, does not hide the word.

    The message gives the line the word starts on and quotes it on one
    line.
    """
    first, second = word.split("-")
    text = f"It is {first}-\n{second}, or\n{first}\n    {second}.\n"
    assert uses(check(repo, {"doc.md": text})) == [
        f'doc.md:1: "{first}- {second}"',
        f'doc.md:3: "{first} {second}"',
    ]


@pytest.mark.parametrize("word", HYPHENATED)
@pytest.mark.parametrize(
    "joint",
    [
        pytest.param("\r\n", id="a Windows line break"),
        pytest.param("\n\u00a0\u00a0", id="indented with non-breaking spaces"),
        pytest.param(" \u2014\r\n\t", id="a dash, a line break and a tab"),
        pytest.param("_\n_", id="underscores either side of the break"),
    ],
)
def test_one_line_break_in_the_joint_is_a_use(
    repo: GitRepo, word: str, joint: str
) -> None:
    """Any one line break, with spaces or dashes around it, joins halves."""
    first, second = word.split("-")
    text = f"Intro.\nIt is {first}{joint}{second}.\n"
    found = uses(check(repo, {"doc.md": text}))
    assert len(found) == 1
    assert found[0].startswith("doc.md:2: ")


@pytest.mark.parametrize("word", HYPHENATED)
@pytest.mark.parametrize(
    "joint",
    [
        pytest.param("\n\n", id="a blank line"),
        pytest.param("-\n   \n", id="a hyphen, then a line of spaces"),
        pytest.param("\r\n\r\n", id="a blank line, Windows line breaks"),
        pytest.param("\n\u00a0\n", id="a line of a non-breaking space"),
        pytest.param("\n\n\n\n  ", id="several blank lines"),
    ],
)
def test_a_blank_line_between_the_halves_is_not_a_use(
    repo: GitRepo, word: str, joint: str
) -> None:
    """A paragraph or heading ends at a blank line; the halves are apart."""
    first, second = word.split("-")
    text = f"A {first}{joint}{second} of the bound.\n"
    assert check(repo, {"doc.md": text}) == []


@pytest.mark.parametrize("word", HYPHENATED)
def test_the_halves_of_a_hyphenated_word_are_not_uses(
    repo: GitRepo, word: str
) -> None:
    """Either half alone, or the two with other text between, is no use."""
    first, second = word.split("-")
    text = f"{first}.\n{second}.\n{first} and {second}.\n{first}. {second}\n"
    assert check(repo, {"doc.md": text}) == []


def test_the_message_names_file_line_and_remedy(repo: GitRepo) -> None:
    """A finding says where it is and what to do about it."""
    problems = check(repo, {"docs/a.md": f"One.\n\nThis is {WORD}.\n"})
    assert problems == [
        f'docs/a.md:3: "{WORD}" is a claim this project does not make; '
        "reword it, or, if it is a disclaimer, list its sentence in "
        "wording-allow.toml"
    ]


def test_a_listed_disclaimer_passes(repo: GitRepo) -> None:
    """A use inside a listed sentence, in the listed file, is excused."""
    files = {"README.md": f"> Pre-release. {DISCLAIMER} Not for use.\n"}
    assert check(repo, files, entry("README.md", DISCLAIMER)) == []


def test_an_unlisted_use_beside_a_listed_one_fails(repo: GitRepo) -> None:
    """The list excuses the sentence, not the word: a new use still fails."""
    files = {"README.md": f"{DISCLAIMER}\n\nNow it is {WORD}.\n"}
    problems = check(repo, files, entry("README.md", DISCLAIMER))
    assert uses(problems) == [f'README.md:3: "{WORD}"']


def test_an_unlisted_use_before_a_listed_one_fails(repo: GitRepo) -> None:
    """A sentence excuses nothing that stands before it in the file."""
    files = {"README.md": f"Now it is {WORD}.\n\n{DISCLAIMER}\n"}
    problems = check(repo, files, entry("README.md", DISCLAIMER))
    assert uses(problems) == [f'README.md:1: "{WORD}"']


def test_a_fragment_may_start_or_end_with_the_word(repo: GitRepo) -> None:
    """The first and the last word of a listed fragment are excused too."""
    starts = f"{WORD} by nobody"
    ends = f"never {WORD}"
    files = {"doc.md": f"It is {starts}.\nIt was {ends}.\n"}
    listed = [entry("doc.md", starts), entry("doc.md", ends)]
    assert check(repo, files, *listed) == []


def test_an_entry_excuses_only_the_file_it_names(repo: GitRepo) -> None:
    """The same sentence in another file is a new use."""
    files = {"README.md": DISCLAIMER + "\n", "docs/x.md": DISCLAIMER + "\n"}
    problems = check(repo, files, entry("README.md", DISCLAIMER))
    assert uses(problems) == [f'docs/x.md:1: "{WORD}"']


def test_a_path_may_be_a_glob_pattern(repo: GitRepo) -> None:
    """A pattern excuses the sentence in every file it matches."""
    line = f"# {DISCLAIMER}\n"
    files = {"a.py": line, "src/pkg/b.py": line, "c.sh": line}
    problems = check(repo, files, entry("*.py", DISCLAIMER))
    assert uses(problems) == [f'c.sh:1: "{WORD}"']


def test_a_sentence_wrapped_over_lines_matches(repo: GitRepo) -> None:
    """White space in a listed sentence matches any white space."""
    sentence = f"We never say it is {WORD} or {OTHER} by anyone."
    wrapped = sentence.replace(f"{WORD} ", f"{WORD}\n  ")
    assert wrapped != sentence
    assert (
        check(repo, {"doc.md": wrapped + "\n"}, entry("doc.md", sentence)) == []
    )


@pytest.mark.parametrize("invisible", INVISIBLE)
def test_invisible_characters_are_ignored_in_the_file_and_the_list(
    repo: GitRepo, invisible: str
) -> None:
    """A listed sentence matches whichever side has invisible characters.

    They are removed from the file and from the listed fragment alike, so
    one hidden in the word or around it neither breaks the match nor slips
    a use past it.
    """
    inv = invisible
    in_file = f"Not inde{inv}pendently {WORD[:3]}{inv}{WORD[3:]}{inv}."
    in_list = f"Not indepen{inv}dently {WORD[:4]}{inv}{WORD[4:]}."
    files = {"a.md": in_file + "\n", "b.md": DISCLAIMER + "\n"}
    listed = [entry("a.md", DISCLAIMER), entry("b.md", in_list)]
    assert check(repo, files, *listed) == []


def test_an_entry_does_not_match_inside_longer_words(repo: GitRepo) -> None:
    """A fragment must start and end on word boundaries of the file."""
    files = {"doc.md": f"This {WORD} tool.\nIt is {WORD} today.\n"}
    problems = check(
        repo,
        files,
        entry("doc.md", f"is {WORD} tool"),
        entry("doc.md", f"is {WORD} to"),
    )
    assert uses(problems[:2]) == [f'doc.md:1: "{WORD}"', f'doc.md:2: "{WORD}"']
    assert "this entry excuses nothing" in problems[2]
    assert "this entry excuses nothing" in problems[3]
    assert len(problems) == 4


def test_an_entry_may_start_and_end_with_punctuation(repo: GitRepo) -> None:
    """A fragment that begins or ends with a symbol matches as written."""
    fragment = f"*{WORD}* (never claimed)"
    files = {"doc.md": f"| term*{WORD}* (never claimed)| x |\n"}
    assert check(repo, files, entry("doc.md", fragment)) == []


def test_an_entry_that_excuses_nothing_fails(repo: GitRepo) -> None:
    """A stale entry is a failure, so the list cannot rot."""
    problems = check(
        repo,
        {"README.md": "Nothing to see.\n"},
        entry("README.md", DISCLAIMER),
        entry("gone.md", DISCLAIMER),
    )
    assert problems == [
        f"{repo.root / ALLOW}:1: this entry excuses nothing: no file "
        f"matching 'README.md' has a forbidden word inside {DISCLAIMER!r}; "
        "remove it",
        f"{repo.root / ALLOW}:6: this entry excuses nothing: no file "
        f"matching 'gone.md' has a forbidden word inside {DISCLAIMER!r}; "
        "remove it",
    ]


def test_the_allow_list_itself_is_not_read(repo: GitRepo) -> None:
    """The list quotes what it excuses, so it cannot be held to the rule."""
    files = {"README.md": DISCLAIMER + "\n"}
    assert check(repo, files, entry("README.md", DISCLAIMER)) == []
    assert ALLOW in repo.git("ls-files")


def test_an_allow_list_outside_the_repository_works(
    repo: GitRepo, tmp_path: pathlib.Path
) -> None:
    """The list may live elsewhere; then no tracked file is skipped."""
    outside = tmp_path / "elsewhere.toml"
    outside.write_text(entry("README.md", DISCLAIMER), encoding="utf-8")
    repo.track({"README.md": DISCLAIMER + "\n", ALLOW: f"x = '{WORD}'\n"})
    assert uses(wording.check(repo.root, outside)) == [f'{ALLOW}:1: "{WORD}"']


def test_a_file_that_is_not_utf8_is_reported(repo: GitRepo) -> None:
    """A text file that cannot be decoded cannot be read for claims."""
    repo.track({"doc.md": "x\n", ALLOW: ""})
    (repo.root / "doc.md").write_bytes(b"\xff\xfe\n")
    assert wording.check(repo.root, repo.root / ALLOW) == [
        "doc.md:1: the file is not valid UTF-8"
    ]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param("[[allow]\n", "cannot be read", id="not TOML"),
        pytest.param("other = 1\n", "only top-level key", id="unknown key"),
        pytest.param("allow = 'x'\n", "only top-level key", id="not a list"),
        pytest.param("allow = [1]\n", ":1: an entry needs", id="not a table"),
        pytest.param(
            "[[allow]]\npath = 'a.md'\ntext = 'x'\n",
            ":1: an entry needs exactly the keys path, text and reason",
            id="missing key",
        ),
        pytest.param(
            entry("a.md", DISCLAIMER) + "extra = 1\n",
            ":1: an entry needs",
            id="extra key",
        ),
        pytest.param(
            entry("a.md", DISCLAIMER, reason=" "),
            ":1: an entry needs",
            id="blank reason",
        ),
        pytest.param(
            "[[allow]]\npath = 'a.md'\ntext = 1\nreason = 'r'\n",
            ":1: an entry needs",
            id="text not a string",
        ),
        pytest.param(
            entry("a.md", DISCLAIMER) + entry("a.md", WORD),
            ":6: the text must be the sentence or line fragment",
            id="bare word",
        ),
        pytest.param(
            entry("a.md", f"*{WORD}*, {OTHER}"),
            ":1: the text must be the sentence or line fragment",
            id="bare words and punctuation",
        ),
        pytest.param(
            entry("a.md", f"__{WORD}__ _{OTHER}_"),
            ":1: the text must be the sentence or line fragment",
            id="bare words and underscores",
        ),
        pytest.param(
            entry("a.md", f"\u200b{WORD[:2]}\u00ad{WORD[2:]}\u2060"),
            ":1: the text must be the sentence or line fragment",
            id="bare word and invisible characters",
        ),
        pytest.param(
            entry("a.md", "No such word here."),
            ":1: the text must be the sentence or line fragment",
            id="no forbidden word",
        ),
    ],
)
def test_a_malformed_allow_list_is_refused(
    tmp_path: pathlib.Path, content: str, message: str
) -> None:
    """The list must be TOML of the fixed shape, each entry a real fragment."""
    allow_file = tmp_path / ALLOW
    allow_file.write_text(content, encoding="utf-8")
    with pytest.raises(wording.AllowListError) as raised:
        wording.load_allowances(allow_file)
    assert message in str(raised.value)
    assert str(raised.value).startswith(str(allow_file))


def test_a_missing_allow_list_is_refused(tmp_path: pathlib.Path) -> None:
    """Without the list the check does not guess."""
    with pytest.raises(wording.AllowListError, match="cannot be read"):
        wording.load_allowances(tmp_path / ALLOW)


def test_entries_are_loaded_in_order_with_their_lines(
    tmp_path: pathlib.Path,
) -> None:
    """Each entry remembers where it starts in the file."""
    allow_file = tmp_path / ALLOW
    allow_file.write_text(
        "# a comment\n" + entry("a.md", DISCLAIMER) + entry("*.py", DISCLAIMER),
        encoding="utf-8",
    )
    loaded = wording.load_allowances(allow_file)
    assert [(item.line, item.path, item.text) for item in loaded] == [
        (2, "a.md", DISCLAIMER),
        (7, "*.py", DISCLAIMER),
    ]
    assert loaded[0].reason == "a disclaimer"


def test_an_inline_list_of_entries_is_placed_on_line_one(
    tmp_path: pathlib.Path,
) -> None:
    """Entries not written as ``[[allow]]`` tables still load."""
    allow_file = tmp_path / ALLOW
    allow_file.write_text(
        f"allow = [{{path = 'a.md', text = '{DISCLAIMER}', reason = 'r'}}]\n",
        encoding="utf-8",
    )
    assert [item.line for item in wording.load_allowances(allow_file)] == [1]


def test_an_empty_allow_list_is_valid(tmp_path: pathlib.Path) -> None:
    """A project with nothing to excuse has an empty list."""
    allow_file = tmp_path / ALLOW
    allow_file.write_text("", encoding="utf-8")
    assert wording.load_allowances(allow_file) == []


def test_main_passes_with_every_use_listed(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 0; the allow-list is found in the root by default."""
    repo.track(
        {"README.md": DISCLAIMER + "\n", ALLOW: entry("README.md", DISCLAIMER)}
    )
    assert wording.main(["--root", str(repo.root)]) == 0
    assert capsys.readouterr().out == (
        "wording: no unlisted claim, no unused entry\n"
    )


def test_main_fails_on_an_unlisted_use(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 1, each problem on its own line, then a count."""
    repo.track({"README.md": f"{WORD}\n", ALLOW: ""})
    assert wording.main(["--root", str(repo.root)]) == 1
    output = capsys.readouterr().out.splitlines()
    assert output[0].startswith(f'README.md:1: "{WORD}" is a claim')
    assert output[1] == "wording: 1 problem(s)"


def test_main_takes_another_allow_list(
    repo: GitRepo, tmp_path: pathlib.Path
) -> None:
    """``--allow`` replaces the default list."""
    other = tmp_path / "other.toml"
    other.write_text(entry("README.md", DISCLAIMER), encoding="utf-8")
    repo.track({"README.md": DISCLAIMER + "\n", ALLOW: ""})
    assert wording.main(["--root", str(repo.root)]) == 1
    assert wording.main(["--root", str(repo.root), "--allow", str(other)]) == 0


def test_main_cannot_run_without_an_allow_list(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 2 when the list is missing."""
    repo.track({"README.md": "x\n"})
    assert wording.main(["--root", str(repo.root)]) == 2
    assert "cannot be read" in capsys.readouterr().err


def test_main_cannot_run_outside_a_repository(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 2, with Git's reason on standard error."""
    (tmp_path / ALLOW).write_text("", encoding="utf-8")
    assert wording.main(["--root", str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("wording: git ls-files -z failed")


def test_the_module_runs_as_a_script(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``python -m devtools.wording`` exits with the status of ``main``."""
    repo.track({"README.md": f"{WORD}\n", ALLOW: ""})
    monkeypatch.chdir(repo.root)
    monkeypatch.setattr(sys, "argv", ["wording"])
    monkeypatch.delitem(sys.modules, "devtools.wording")
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("devtools.wording", run_name="__main__")
    assert raised.value.code == 1
