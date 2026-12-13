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

"""Tests for the commit gates."""

from collections.abc import Callable, Iterator, Mapping, Sequence
import pathlib
import runpy
import shlex
import signal
import subprocess
import sys
import types
from typing import Any

import pytest

from devtools import _git
from devtools import commits
from tests.devtools.gitrepo import ASSISTANT
from tests.devtools.gitrepo import ASSISTED
from tests.devtools.gitrepo import BOT
from tests.devtools.gitrepo import PERSON
from tests.devtools.gitrepo import SIGNED_OFF
from tests.devtools.gitrepo import GitRepo


# A "test file" for the replay: it fails until the feature file exists.
FEATURE_TEST = """\
import pathlib

if not pathlib.Path("src/feature.py").is_file():
    raise SystemExit("the feature is missing")
"""
PYTHON = shlex.join([sys.executable])


def make(
    subject: str = "docs: describe",
    *,
    author: str = PERSON,
    body: Sequence[str] = (),
    trailers: Sequence[str] = (),
    changes: Sequence[tuple[str, str]] = (),
    revision: str = "0123456789abcdef0123456789abcdef",
    parents: Sequence[str] = (),
) -> commits.Commit:
    """A commit built by hand, for rules that need no repository.

    Its message is the subject, the paragraphs of ``body`` and the trailer
    block, each after an empty line.
    """
    name, _, email = author.partition(" <")
    paragraphs = [subject, *body]
    if trailers:
        paragraphs.append("\n".join(trailers))
    return commits.Commit(
        revision=revision,
        parents=tuple(parents),
        author_name=name,
        author_email=email.rstrip(">"),
        subject=subject,
        message="\n\n".join(paragraphs),
        trailers=tuple(
            (key.lower(), value.strip())
            for key, _, value in (line.partition(":") for line in trailers)
        ),
        changes=tuple(changes),
    )


def start(repo: GitRepo) -> str:
    """Makes the first commit of a repository and returns it as the base."""
    return repo.commit(
        "chore: start", {"README.md": "x\n"}, trailers=[SIGNED_OFF]
    )


def by_person(
    repo: GitRepo, subject: str, files: dict[str, str] | None = None
) -> str:
    """A commit by a person, signed off by that person."""
    return repo.commit(subject, files, trailers=[SIGNED_OFF])


def by_assistant(
    repo: GitRepo, subject: str, files: dict[str, str] | None = None
) -> str:
    """A commit made in the assistant's session, as ADR 0010 asks."""
    return repo.commit(subject, files, author=ASSISTANT, trailers=[ASSISTED])


def problems(repo: GitRepo, base: str) -> list[str]:
    """Runs the three rules over ``base..HEAD``."""
    return commits.check(commits.load_range(repo.root, base, "HEAD"))


def short(revision: str) -> str:
    """The abbreviated name the gate prints."""
    return revision[:12]


# --- reading commits ---


def test_a_commit_is_read_from_the_repository(repo: GitRepo) -> None:
    """Author, subject, trailers, parents and changed files are taken."""
    base = start(repo)
    repo.write("gone.txt", "g\n")
    first = by_person(repo, "docs: add", {"docs/a.md": "a\n"})
    (repo.root / "gone.txt").unlink()
    repo.write("docs/a.md", "changed\n")
    revision = repo.commit(
        "feat(cli)!: add a thing",
        {"src/pkg/thing.py": "x = 1\n"},
        author="Grace Hopper <Grace@Example.org>",
        trailers=[
            "signed-OFF-by: Grace Hopper <grace@example.org>",
            "Assisted-by: Claude (Anthropic)",
            "Refs: one",
            "Refs: two",
        ],
    )
    commit = commits.load_commit(repo.root, "HEAD")
    assert commit == commits.Commit(
        revision=revision,
        parents=(first,),
        author_name="Grace Hopper",
        author_email="Grace@Example.org",
        subject="feat(cli)!: add a thing",
        message=(
            "feat(cli)!: add a thing\n"
            "\n"
            "signed-OFF-by: Grace Hopper <grace@example.org>\n"
            "Assisted-by: Claude (Anthropic)\n"
            "Refs: one\n"
            "Refs: two"
        ),
        trailers=(
            ("signed-off-by", "Grace Hopper <grace@example.org>"),
            ("assisted-by", "Claude (Anthropic)"),
            ("refs", "one"),
            ("refs", "two"),
        ),
        changes=(
            ("M", "docs/a.md"),
            ("D", "gone.txt"),
            ("A", "src/pkg/thing.py"),
        ),
    )
    assert commit.values("Refs") == ["one", "two"]
    assert commit.values("Signed-off-by") == [
        "Grace Hopper <grace@example.org>"
    ]
    assert commit.label == f'{short(revision)} "feat(cli)!: add a thing"'
    assert not commit.is_merge
    assert commits.load_commit(repo.root, base).parents == ()


def test_prose_with_a_colon_is_not_a_trailer(repo: GitRepo) -> None:
    """Only the trailer block at the end of the message counts."""
    start(repo)
    repo.commit(
        "docs: explain",
        trailers=[
            "Note: this paragraph is prose, not a trailer.\n",
            SIGNED_OFF,
        ],
    )
    commit = commits.load_commit(repo.root, "HEAD")
    assert commit.trailers == (("signed-off-by", PERSON),)
    assert commit.message == (
        "docs: explain\n"
        "\n"
        "Note: this paragraph is prose, not a trailer.\n"
        "\n"
        f"{SIGNED_OFF}"
    )


def test_a_range_is_read_parents_first_with_merges(repo: GitRepo) -> None:
    """``base..head`` holds what is new, the merge commits included."""
    base = start(repo)
    repo.git("checkout", "--quiet", "-b", "side")
    side = by_person(repo, "docs: on the side", {"docs/s.md": "s\n"})
    repo.git("checkout", "--quiet", "main")
    main = by_person(repo, "docs: on main", {"docs/m.md": "m\n"})
    repo.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'side'", "side")
    merge = repo.head()
    last = by_person(repo, "docs: after the merge", {"docs/l.md": "l\n"})
    found = commits.load_range(repo.root, base, last)
    assert [commit.revision for commit in found][-2:] == [merge, last]
    assert {commit.revision for commit in found[:2]} == {side, main}
    assert [commit.is_merge for commit in found] == [False, False, True, False]
    assert found[2].parents == (main, side)
    assert commits.load_range(repo.root, last, last) == []


def test_a_revision_is_never_read_as_an_option(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What the caller gives as a revision reaches Git after the options end."""
    start(repo)
    calls: list[list[str]] = []
    real = _git.run

    def record(arguments: Sequence[str], cwd: pathlib.Path) -> str:
        calls.append(list(arguments))
        return real(arguments, cwd)

    monkeypatch.setattr(_git, "run", record)
    commits.load_range(repo.root, "HEAD", "HEAD")
    commits.load_commit(repo.root, "HEAD")
    given = [
        call
        for call in calls
        if "HEAD..HEAD" in call or "HEAD^{commit}" in call
    ]
    assert [call[0] for call in given] == ["rev-list", "rev-parse"]
    assert all(call[-2] == "--end-of-options" for call in given)


# --- conventional commits ---


@pytest.mark.parametrize(
    ("subject", "kind"),
    [
        ("feat: add a command", "feat"),
        ("fix: handle an empty file", "fix"),
        ("test: cover the empty file", "test"),
        ("docs: describe the gate", "docs"),
        ("refactor: split the parser", "refactor"),
        ("build: pin the backend", "build"),
        ("ci: add the lint job", "ci"),
        ("chore: tidy", "chore"),
        ("perf: read once", "perf"),
        ("style: reformat", "style"),
        ("revert: add a command", "revert"),
        ("feat(cli): add a command", "feat"),
        ("build(deps): bump ruff from 0.17.6 to 0.17.7", "build"),
        ("fix(key store): handle spaces", "fix"),
        ("feat!: drop the old format", "feat"),
        ("refactor(kernel)!: rename Digest", "refactor"),
        ("docs: x", "docs"),
    ],
)
def test_a_conventional_subject_gives_its_type(subject: str, kind: str) -> None:
    """Each of the eleven types, with optional scope and ``!``, is accepted."""
    assert make(subject).kind == kind


def test_the_types_are_the_ones_the_brief_lists() -> None:
    """Eleven types, no more and no fewer."""
    assert commits.TYPES == (
        "feat",
        "fix",
        "test",
        "docs",
        "refactor",
        "build",
        "ci",
        "chore",
        "perf",
        "style",
        "revert",
    )


@pytest.mark.parametrize(
    "subject",
    [
        pytest.param("Add a command", id="no type"),
        pytest.param("feature: add a command", id="unknown type"),
        pytest.param("wip: try something", id="another unknown type"),
        pytest.param("Feat: add a command", id="capitalised type"),
        pytest.param("FIX: handle it", id="upper-case type"),
        pytest.param("feat add a command", id="no colon"),
        pytest.param("feat:add a command", id="no space after the colon"),
        pytest.param("feat:  add a command", id="two spaces after the colon"),
        pytest.param("feat :add a command", id="space before the colon"),
        pytest.param("feat:", id="no description"),
        pytest.param("feat: ", id="blank description"),
        pytest.param("feat(): add a command", id="empty scope"),
        pytest.param(
            "feat( cli): add a command", id="scope starts with a space"
        ),
        pytest.param("feat(a(b)): add a command", id="nested brackets"),
        pytest.param("feat(cli: add a command", id="unclosed scope"),
        pytest.param("feat!(cli): add a command", id="mark before the scope"),
        pytest.param("feat(cli) : add a command", id="space after the scope"),
        pytest.param("fixup! feat: add a command", id="fixup commit"),
        pytest.param('Revert "feat: add a command"', id="Git's own revert"),
        pytest.param("Merge branch 'side'", id="merge subject"),
        pytest.param("", id="empty subject"),
    ],
)
def test_a_subject_that_is_not_conventional_has_no_type(subject: str) -> None:
    """Every departure from ``<type>[(scope)][!]: <description>`` fails."""
    assert make(subject).kind is None


def test_check_reports_each_unconventional_subject(repo: GitRepo) -> None:
    """The message names the commit and spells out the form."""
    base = start(repo)
    by_person(repo, "docs: fine")
    bad = by_person(repo, "Add things")
    worse = by_person(repo, "feat:no space")
    expected = (
        "the subject is not a Conventional Commit; write "
        "<type>[(scope)][!]: <description>, with type one of feat, fix, test, "
        "docs, refactor, build, ci, chore, perf, style, revert"
    )
    assert problems(repo, base) == [
        f'{short(bad)} "Add things": {expected}',
        f'{short(worse)} "feat:no space": {expected}',
    ]


# --- test before code ---


@pytest.mark.parametrize(
    ("subject", "path", "needed"),
    [
        ("feat: add", "src/weightstamp/cli/main.py", True),
        ("fix: mend", "src/weightstamp/__init__.py", True),
        ("feat: add", "devtools/licences.py", True),
        ("fix(gates)!: mend", "devtools/commits.py", True),
        ("feat: describe", "docs/plan.md", False),
        ("fix: correct a link", "README.md", False),
        ("feat: add a test helper", "tests/unit/test_x.py", False),
        ("fix: pin", "pyproject.toml", False),
        ("feat: not the package", "srcs/other.py", False),
        ("feat: not the tools", "tools/devtools/x.sh", False),
        ("refactor: move", "src/weightstamp/cli/main.py", False),
        ("test: cover", "src/weightstamp/testing.py", False),
        ("docs: document", "devtools/README.md", False),
        ("Add things", "src/weightstamp/x.py", False),
    ],
)
def test_the_order_rule_binds_feat_and_fix_on_code(
    subject: str, path: str, needed: bool
) -> None:
    """Only ``feat`` and ``fix`` commits under src/ or devtools/ need a test."""
    assert make(subject, changes=[("M", path)]).needs_test is needed


def test_code_removed_is_code_changed() -> None:
    """Deleting a file under src/ counts as changing it."""
    assert make(
        "fix: drop", changes=[("D", "src/weightstamp/old.py")]
    ).needs_test


def test_a_feat_directly_after_a_test_passes(repo: GitRepo) -> None:
    """``test`` then ``feat``, and ``test`` then ``fix``, are in order."""
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "a\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "a\n"})
    by_assistant(
        repo, "test(gates): the mended tool", {"tests/test_tool.py": "b\n"}
    )
    by_assistant(repo, "fix(gates): mend the tool", {"devtools/tool.py": "b\n"})
    assert problems(repo, base) == []


def test_a_feat_without_a_preceding_test_fails(repo: GitRepo) -> None:
    """Code first is reported, with the commit named."""
    base = start(repo)
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "a\n"})
    by_person(repo, "test: the feature", {"tests/test_feature.py": "a\n"})
    by_person(repo, "docs: explain")
    fix = by_person(repo, "fix: mend the tool", {"devtools/tool.py": "b\n"})
    message = (
        "changes code under src/ or devtools/ but does not come directly "
        "after a test: commit"
    )
    assert problems(repo, base) == [
        f'{short(feat)} "feat: the feature": {message}',
        f'{short(fix)} "fix: mend the tool": {message}',
    ]


def test_one_test_commit_covers_one_code_commit(repo: GitRepo) -> None:
    """A second ``feat`` in a row needs a test commit of its own."""
    base = start(repo)
    by_person(repo, "test: both features", {"tests/test_both.py": "a\n"})
    by_person(repo, "feat: the first", {"src/one.py": "a\n"})
    second = by_person(repo, "feat: the second", {"src/two.py": "a\n"})
    assert problems(repo, base) == [
        f'{short(second)} "feat: the second": changes code under src/ or '
        "devtools/ but does not come directly after a test: commit"
    ]


def test_a_feat_that_touches_only_documents_is_exempt(repo: GitRepo) -> None:
    """Documentation, configuration and tests need no test commit first."""
    base = start(repo)
    by_person(repo, "feat: describe the plan", {"docs/plan.md": "a\n"})
    by_person(
        repo, "fix: correct the workflow", {".github/workflows/ci.yml": "a\n"}
    )
    by_person(repo, "feat: nothing at all")
    assert problems(repo, base) == []


def test_the_test_commit_must_be_inside_the_range(repo: GitRepo) -> None:
    """A range that starts with the code commit has no test to show."""
    start(repo)
    test = by_person(
        repo, "test: the feature", {"tests/test_feature.py": "a\n"}
    )
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "a\n"})
    assert problems(repo, test) == [
        f'{short(feat)} "feat: the feature": changes code under src/ or '
        "devtools/ but does not come directly after a test: commit"
    ]


def test_a_root_commit_has_nothing_before_it(repo: GitRepo) -> None:
    """A history that begins with code begins out of order."""
    feat = by_person(repo, "feat: begin", {"src/feature.py": "a\n"})
    found = [commits.load_commit(repo.root, feat)]
    assert commits.check(found) == [
        f'{short(feat)} "feat: begin": changes code under src/ or devtools/ '
        "but does not come directly after a test: commit"
    ]


def test_merge_commits_are_skipped(repo: GitRepo) -> None:
    """A merge commit is held to none of the rules.

    It needs no conventional subject and no sign-off, and a ``feat`` after
    it still directly follows the ``test`` before it.
    """
    base = start(repo)
    repo.git("checkout", "--quiet", "-b", "side")
    by_person(repo, "docs: on the side", {"docs/s.md": "s\n"})
    repo.git("checkout", "--quiet", "main")
    by_person(repo, "test: the feature", {"tests/test_feature.py": "a\n"})
    repo.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'side'", "side")
    by_person(repo, "feat: the feature", {"src/feature.py": "a\n"})
    found = commits.load_range(repo.root, base, "HEAD")
    assert [commit.subject for commit in found if commit.is_merge] == [
        "Merge branch 'side'"
    ]
    assert commits.check(found) == []


def test_two_merges_in_a_row_are_both_stepped_over() -> None:
    """Looking back goes through every merge commit to the first parent."""
    test = make("test: it", revision="t" * 40, parents=["base"])
    side = make("docs: side", revision="s" * 40, parents=["base"])
    first = make("Merge 1", revision="1" * 40, parents=[test.revision, "x"])
    second = make("Merge 2", revision="2" * 40, parents=[first.revision, "y"])
    feat = make(
        "feat: it",
        revision="f" * 40,
        parents=[second.revision],
        changes=[("A", "src/it.py")],
    )
    history = [test, side, first, second, feat]
    assert list(commits.ordered(history)) == [
        (None, test),
        (None, side),
        (test, feat),
    ]


def test_order_follows_parents_not_the_listing(repo: GitRepo) -> None:
    """Standing next to a ``test`` commit in the list is not enough.

    A ``feat`` on a merged side branch directly follows its own parent, not
    whatever the listing happens to put before it.
    """
    base = start(repo)
    repo.git("checkout", "--quiet", "-b", "side")
    feat = by_person(repo, "feat: from the side", {"src/side.py": "s\n"})
    repo.git("checkout", "--quiet", "main")
    by_person(repo, "test: something else", {"tests/test_else.py": "a\n"})
    repo.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'side'", "side")
    assert problems(repo, base) == [
        f'{short(feat)} "feat: from the side": changes code under src/ or '
        "devtools/ but does not come directly after a test: commit"
    ]


# --- the sign-off rule ---


def test_a_persons_commit_with_a_matching_sign_off_passes() -> None:
    """Name and e-mail of the sign-off are the author's."""
    assert commits.signoff_problems(make(trailers=[SIGNED_OFF])) == []


def test_the_e_mail_is_compared_without_regard_to_case() -> None:
    """``Ada@Example.org`` and ``ada@example.org`` are one address."""
    commit = make(
        author="Ada Tester <Ada@Example.ORG>",
        trailers=["Signed-off-by: Ada Tester <ada@example.org>"],
    )
    assert commits.signoff_problems(commit) == []


def test_one_matching_sign_off_among_several_is_enough() -> None:
    """Other people may sign off as well."""
    commit = make(
        trailers=["Signed-off-by: Grace Hopper <grace@example.org>", SIGNED_OFF]
    )
    assert commits.signoff_problems(commit) == []


def test_a_person_may_disclose_assistance_and_sign_off() -> None:
    """``Assisted-by`` on a person's commit changes nothing."""
    assert commits.signoff_problems(make(trailers=[ASSISTED, SIGNED_OFF])) == []


@pytest.mark.parametrize(
    "trailers",
    [
        pytest.param([], id="no trailer"),
        pytest.param([ASSISTED], id="only Assisted-by"),
        pytest.param(
            ["Signed-off-by: Grace Hopper <grace@example.org>"],
            id="someone else",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <ada@elsewhere.example>"],
            id="another e-mail",
        ),
        pytest.param(
            ["Signed-off-by: A. Tester <ada@example.org>"], id="another name"
        ),
        pytest.param(["Signed-off-by: Ada Tester"], id="no e-mail"),
        pytest.param(["Signed-off-by: <ada@example.org>"], id="no name"),
        pytest.param(
            ["Signed-off-by: dependabot[bot] <support@github.com>"],
            id="a bot's sign-off",
        ),
    ],
)
def test_a_persons_commit_without_a_matching_sign_off_fails(
    trailers: Sequence[str],
) -> None:
    """Every other commit must carry its author's own sign-off."""
    assert commits.signoff_problems(make(trailers=trailers)) == [
        "must carry Signed-off-by: Ada Tester <ada@example.org>, matching "
        "its author"
    ]


def test_the_assistants_commit_passes_with_assisted_by_and_no_sign_off() -> (
    None
):
    """The author e-mail marks the commit as the assistant's."""
    commit = make(author=ASSISTANT, trailers=[ASSISTED])
    assert commits.signoff_problems(commit) == []
    shouting = make(
        author="Claude <NoReply@Anthropic.com>", trailers=[ASSISTED]
    )
    assert commits.signoff_problems(shouting) == []


@pytest.mark.parametrize(
    "trailers",
    [
        pytest.param([], id="no trailer"),
        pytest.param(["Assisted-by:"], id="a trailer without a value"),
        pytest.param(["Assisted-by:   "], id="a trailer with a blank value"),
        pytest.param(["Co-Authored-By: Claude <x@y.example>"], id="another"),
    ],
)
def test_the_assistants_commit_fails_without_assisted_by(
    trailers: Sequence[str],
) -> None:
    """Assistance must be disclosed, and the trailer must name the tool."""
    commit = make(author=ASSISTANT, trailers=trailers)
    assert commits.signoff_problems(commit) == [
        "is the assistant's commit and must carry an Assisted-by: trailer "
        "that names the tool"
    ]


def test_one_assisted_by_trailer_with_a_value_is_enough() -> None:
    """An empty trailer beside a filled one does no harm."""
    commit = make(author=ASSISTANT, trailers=["Assisted-by:", ASSISTED])
    assert commits.signoff_problems(commit) == []


def test_an_empty_assisted_by_trailer_is_read_from_the_repository(
    repo: GitRepo,
) -> None:
    """Git keeps a trailer without a value; the rule does not accept it."""
    base = start(repo)
    empty = repo.commit(
        "docs: undisclosed", author=ASSISTANT, trailers=["Assisted-by:"]
    )
    assert commits.load_commit(repo.root, empty).values("Assisted-by") == [""]
    assert problems(repo, base) == [
        f'{short(empty)} "docs: undisclosed": is the assistant\'s commit and '
        "must carry an Assisted-by: trailer that names the tool"
    ]


@pytest.mark.parametrize(
    "signoff",
    [
        pytest.param(
            "Signed-off-by: Claude <noreply@anthropic.com>", id="its own"
        ),
        pytest.param(SIGNED_OFF, id="a person's"),
    ],
)
def test_the_assistants_commit_fails_with_any_sign_off(signoff: str) -> None:
    """An assistant never adds ``Signed-off-by``, its own or anyone's."""
    commit = make(author=ASSISTANT, trailers=[ASSISTED, signoff])
    assert commits.signoff_problems(commit) == [
        "is the assistant's commit and must not carry Signed-off-by: (an "
        "assistant cannot make that declaration)"
    ]


@pytest.mark.parametrize(
    "line",
    [
        pytest.param(SIGNED_OFF, id="as a trailer would be written"),
        pytest.param(f"  {SIGNED_OFF}", id="indented"),
        pytest.param("signed-off-by : someone", id="lower case, spaced"),
        pytest.param("SIGNED-OFF-BY:", id="upper case, no value"),
    ],
)
def test_the_assistants_commit_fails_with_a_sign_off_anywhere_in_the_message(
    line: str,
) -> None:
    """A sign-off line above the trailer block is still a sign-off.

    Git does not list it as a trailer, but a tool that reads the whole
    message for sign-offs would count it.
    """
    commit = make(
        author=ASSISTANT,
        body=[line, "A paragraph of prose after it."],
        trailers=[ASSISTED],
    )
    assert commit.values("Signed-off-by") == []
    assert commits.signoff_problems(commit) == [
        "is the assistant's commit and must not carry Signed-off-by: (an "
        "assistant cannot make that declaration)"
    ]


def test_words_about_signing_off_are_not_a_sign_off() -> None:
    """Only a line that starts with the trailer's name counts."""
    commit = make(
        author=ASSISTANT,
        body=["This commit never adds Signed-off-by: to anything."],
        trailers=[ASSISTED],
    )
    assert commit.signoff_lines == []
    assert commits.signoff_problems(commit) == []


def test_a_sign_off_outside_the_trailers_is_read_from_the_repository(
    repo: GitRepo,
) -> None:
    """The whole message of a real commit is read, not only its trailers."""
    base = start(repo)
    hidden = repo.commit(
        "docs: assisted",
        author=ASSISTANT,
        trailers=[f"{SIGNED_OFF}\n", "Prose, then the trailers.\n", ASSISTED],
    )
    commit = commits.load_commit(repo.root, hidden)
    assert commit.trailers == (("assisted-by", "Claude (Anthropic)"),)
    assert commit.signoff_lines == [SIGNED_OFF]
    assert problems(repo, base) == [
        f'{short(hidden)} "docs: assisted": is the assistant\'s commit and '
        "must not carry Signed-off-by: (an assistant cannot make that "
        "declaration)"
    ]


def test_a_persons_sign_off_must_be_a_trailer() -> None:
    """For the sign-off a person must carry, Git's own reading decides."""
    commit = make(body=[SIGNED_OFF, "Prose after it."], trailers=["Refs: 1"])
    assert commits.signoff_problems(commit) == [
        "must carry Signed-off-by: Ada Tester <ada@example.org>, matching "
        "its author"
    ]


def test_both_faults_of_an_assistants_commit_are_reported() -> None:
    """No ``Assisted-by`` and a ``Signed-off-by``: two problems."""
    commit = make(author=ASSISTANT, trailers=[SIGNED_OFF])
    assert len(commits.signoff_problems(commit)) == 2


@pytest.mark.parametrize(
    "trailers",
    [
        pytest.param([], id="no trailer"),
        pytest.param(
            ["Signed-off-by: dependabot[bot] <support@github.com>"],
            id="its own sign-off",
        ),
    ],
)
def test_a_bots_commit_is_exempt(trailers: Sequence[str]) -> None:
    """An author name ending in ``[bot]`` is an automated account."""
    assert commits.signoff_problems(make(author=BOT, trailers=trailers)) == []


def test_a_bot_name_does_not_exempt_the_assistants_address() -> None:
    """The assistant's rule is applied first."""
    commit = make(author="claude[bot] <noreply@anthropic.com>")
    assert commits.signoff_problems(commit) != []


def test_check_applies_the_sign_off_rule_to_every_commit(repo: GitRepo) -> None:
    """Each kind of author is judged by its own branch of the rule."""
    base = start(repo)
    by_person(repo, "docs: signed")
    by_assistant(repo, "docs: assisted")
    repo.commit("build(deps): bump a tool", author=BOT)
    unsigned = repo.commit("docs: unsigned")
    undisclosed = repo.commit("docs: undisclosed", author=ASSISTANT)
    signed = repo.commit(
        "docs: signed by the assistant",
        author=ASSISTANT,
        trailers=[ASSISTED, "Signed-off-by: Claude <noreply@anthropic.com>"],
    )
    assert problems(repo, base) == [
        f'{short(unsigned)} "docs: unsigned": must carry Signed-off-by: Ada '
        "Tester <ada@example.org>, matching its author",
        f'{short(undisclosed)} "docs: undisclosed": is the assistant\'s commit '
        "and must carry an Assisted-by: trailer that names the tool",
        f'{short(signed)} "docs: signed by the assistant": is the assistant\'s '
        "commit and must not carry Signed-off-by: (an assistant cannot make "
        "that declaration)",
    ]


# --- the command line: check ---


def test_check_passes_and_counts_the_commits(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 0 and one line naming the range."""
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "a\n"})
    head = by_assistant(repo, "feat: the feature", {"src/feature.py": "a\n"})
    arguments = [
        "check",
        "--root",
        str(repo.root),
        "--base",
        base,
        "--head",
        head,
    ]
    assert commits.main(arguments) == 0
    assert capsys.readouterr().out == (
        f"commits: 2 commit(s) in {base}..{head} follow the subject, order "
        "and sign-off rules\n"
    )


def test_check_fails_and_names_each_commit(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 1; every problem starts with the commit it is about."""
    base = start(repo)
    bad = repo.commit("Feature", {"src/feature.py": "a\n"})
    arguments = [
        "check",
        "--root",
        str(repo.root),
        "--base",
        base,
        "--head",
        "HEAD",
    ]
    assert commits.main(arguments) == 1
    output = capsys.readouterr().out.splitlines()
    assert len(output) == 3
    assert output[0].startswith(f'{short(bad)} "Feature": the subject is not')
    assert output[1].startswith(
        f'{short(bad)} "Feature": must carry Signed-off'
    )
    assert output[2] == f"commits: 2 problem(s) in {base}..HEAD"


def merge_with_a_change_of_its_own(repo: GitRepo) -> str:
    """Merges a side branch and adds a file in the merge commit itself."""
    repo.git("checkout", "--quiet", "-b", "side")
    by_person(repo, "docs: on the side", {"docs/s.md": "s\n"})
    repo.git("checkout", "--quiet", "main")
    by_person(repo, "docs: on main", {"docs/m.md": "m\n"})
    repo.git("merge", "--quiet", "--no-ff", "--no-commit", "side")
    repo.track({"src/pkg/slipped_in.py": "x = 1\n"})
    repo.git("commit", "--quiet", "-m", "whatever subject, no sign-off")
    assert commits.load_commit(repo.root, "HEAD").is_merge
    return repo.head()


def test_check_names_the_merge_commits_it_leaves_out(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """A merge commit is held to no rule, and the output says which.

    A merge commit can carry changes of its own. The check does not judge
    them; it names every merge commit it left out, so that a passing run
    does not read as if it had.
    """
    base = start(repo)
    merge = merge_with_a_change_of_its_own(repo)
    arguments = ["check", "--root", str(repo.root), "--base", base]
    assert commits.main([*arguments, "--head", "HEAD"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f'commits: not checked: {short(merge)} "whatever subject, no '
        'sign-off": a merge commit; what it changes itself is held to none '
        "of these rules",
        f"commits: 2 commit(s) in {base}..HEAD follow the subject, order and "
        "sign-off rules; 1 merge commit(s) not checked",
    ]


def test_check_names_the_merge_commits_when_it_fails_too(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Problems first, then what was left out, then the count."""
    base = start(repo)
    merge = merge_with_a_change_of_its_own(repo)
    bad = repo.commit("docs: unsigned")
    arguments = ["check", "--root", str(repo.root), "--base", base]
    assert commits.main([*arguments, "--head", "HEAD"]) == 1
    output = capsys.readouterr().out.splitlines()
    assert len(output) == 3
    assert output[0].startswith(f'{short(bad)} "docs: unsigned": must carry')
    assert output[1].startswith(f"commits: not checked: {short(merge)} ")
    assert output[2] == f"commits: 1 problem(s) in {base}..HEAD"


def test_check_passes_on_an_empty_range(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Nothing new is nothing wrong."""
    base = start(repo)
    arguments = [
        "check",
        "--root",
        str(repo.root),
        "--base",
        base,
        "--head",
        base,
    ]
    assert commits.main(arguments) == 0
    assert capsys.readouterr().out.startswith("commits: 0 commit(s) in ")


@pytest.mark.parametrize(
    "arguments",
    [
        pytest.param(
            ["check", "--base", "nowhere", "--head", "HEAD"], id="check"
        ),
        pytest.param(
            ["check", "--base=--all", "--head", "HEAD"],
            id="option as a revision",
        ),
        pytest.param(
            ["replay", "--base", "HEAD", "--head", "nowhere"], id="replay"
        ),
        pytest.param(
            ["merge-signoff", "--commit", "nowhere"], id="merge-signoff"
        ),
        pytest.param(
            ["merge-signoff", "--commit=--all"], id="option as a commit"
        ),
    ],
)
def test_an_unknown_revision_cannot_be_checked(
    repo: GitRepo, capsys: pytest.CaptureFixture[str], arguments: list[str]
) -> None:
    """Exit status 2, with Git's reason, for a name Git does not know."""
    start(repo)
    assert commits.main([*arguments, "--root", str(repo.root)]) == 2
    assert capsys.readouterr().err.startswith("commits: git rev-")


def test_a_sub_command_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    """Running the module without a sub-command is a usage error."""
    with pytest.raises(SystemExit) as raised:
        commits.main([])
    assert raised.value.code == 2
    assert "usage: python -m devtools.commits" in capsys.readouterr().err


# --- replay ---


def replay_arguments(
    repo: GitRepo, base: str, command: str = PYTHON
) -> list[str]:
    """The command line for a replay of ``base..HEAD`` with a stub command."""
    return [
        "replay",
        "--root",
        str(repo.root),
        "--base",
        base,
        "--head",
        "HEAD",
        "--command",
        command,
    ]


def test_replay_shows_red_then_green(
    repo: GitRepo, capfd: pytest.CaptureFixture[str]
) -> None:
    """The test fails at the test commit and passes at the next.

    One line of evidence, exit status 0, and the command's own output on
    standard error.
    """
    base = start(repo)
    test = by_person(
        repo,
        "test: the feature exists",
        {"tests/test_feature.py": FEATURE_TEST},
    )
    feat = by_person(
        repo, "feat: add the feature", {"src/feature.py": "x = 1\n"}
    )
    assert commits.main(replay_arguments(repo, base)) == 0
    captured = capfd.readouterr()
    assert captured.out.splitlines() == [
        f'red then green: {short(feat)} "feat: add the feature": '
        "tests/test_feature.py: exit status 1 at the test commit "
        f'{short(test)} "test: the feature exists", exit status 0 at this '
        "commit",
        f"commits: 1 feat or fix commit(s) on code in {base}..HEAD; each "
        "shows red then green",
    ]
    assert (
        f"tests/test_feature.py at {short(test)}: exit status 1" in captured.err
    )
    assert "the feature is missing" in captured.err
    assert (
        f"tests/test_feature.py at {short(feat)}: exit status 0" in captured.err
    )


def test_replay_leaves_the_repository_as_it_was(repo: GitRepo) -> None:
    """The temporary worktrees are removed and the checkout is untouched."""
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    head = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    repo.write("scratch.txt", "not committed\n")
    assert commits.main(replay_arguments(repo, base)) == 0
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert repo.head() == head
    assert repo.git("status", "--porcelain").split() == ["??", "scratch.txt"]


def test_replay_fails_when_the_test_already_passes(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """A test that is green before the code exists proves nothing."""
    base = start(repo)
    test = by_person(
        repo, "test: nothing much", {"tests/test_feature.py": "\n"}
    )
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    assert commits.main(replay_arguments(repo, base)) == 1
    assert capsys.readouterr().out.splitlines() == [
        f'NOT red then green: {short(feat)} "feat: the feature": '
        "tests/test_feature.py: exit status 0 at the test commit "
        f'{short(test)} "test: nothing much", exit status 0 at this commit; '
        "the tests already pass at the test commit",
        f"commits: 1 feat or fix commit(s) on code in {base}..HEAD; not every "
        "one shows red then green",
    ]


def exits_with(status: int) -> str:
    """A stub command: ``status`` until the feature exists, then 0."""
    code = (
        "import pathlib, sys; "
        f"sys.exit(0 if pathlib.Path('src/feature.py').is_file() else {status})"
    )
    return shlex.join([sys.executable, "-c", code])


def test_red_is_a_failed_test_run_by_pytests_exit_statuses() -> None:
    """1: tests failed. 2: collection stopped. 4: a conftest did not load."""
    assert commits.RED_STATUSES == (1, 2, 4)


@pytest.mark.parametrize("status", [2, 4])
def test_replay_takes_a_collection_or_start_up_failure_as_red(
    repo: GitRepo, capsys: pytest.CaptureFixture[str], status: int
) -> None:
    """A module that does not exist yet stops pytest with status 2 or 4."""
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    arguments = replay_arguments(repo, base, exits_with(status))
    assert commits.main(arguments) == 0
    assert f"exit status {status} at the test commit" in capsys.readouterr().out


@pytest.mark.parametrize(
    "status",
    [
        pytest.param(5, id="no test collected"),
        pytest.param(3, id="internal error"),
        pytest.param(127, id="command not found by a shell"),
    ],
)
def test_replay_fails_when_the_run_at_the_test_commit_is_not_a_failed_test(
    repo: GitRepo, capsys: pytest.CaptureFixture[str], status: int
) -> None:
    """Not every non-zero status is red.

    A test commit that holds no test makes pytest exit with status 5; that
    is no evidence that a test failed before the code existed.
    """
    base = start(repo)
    test = by_person(repo, "test: a placeholder", {"tests/test_feature.py": ""})
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    arguments = replay_arguments(repo, base, exits_with(status))
    assert commits.main(arguments) == 1
    assert capsys.readouterr().out.splitlines()[0] == (
        f'NOT red then green: {short(feat)} "feat: the feature": '
        f"tests/test_feature.py: exit status {status} at the test commit "
        f'{short(test)} "test: a placeholder", exit status 0 at this commit; '
        f"exit status {status} at the test commit is not a failed test run "
        "(red is exit status 1, 2 or 4)"
    )


def test_replay_fails_when_the_code_does_not_make_the_test_pass(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Red must turn green at the very next commit."""
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "fix: something else", {"src/other.py": "x = 1\n"})
    assert commits.main(replay_arguments(repo, base)) == 1
    output = capsys.readouterr().out.splitlines()
    assert output[0].startswith("NOT red then green: ")
    assert output[0].endswith(
        "exit status 1 at this commit; the tests do not pass at this commit"
    )


def test_replay_fails_when_the_code_commit_rewrites_the_test(
    repo: GitRepo, capfd: pytest.CaptureFixture[str]
) -> None:
    """The code must pass the test as it was committed, not a new one.

    A code commit that changes a test file of its test commit shows no
    evidence, and nothing is run for it.
    """
    base = start(repo)
    test = by_person(
        repo,
        "test: the feature",
        {
            "tests/test_feature.py": FEATURE_TEST.replace("feature", "other"),
            "tests/test_kept.py": "\n",
        },
    )
    feat = by_person(
        repo,
        "feat: the feature",
        {"src/feature.py": "x = 1\n", "tests/test_feature.py": "\n"},
    )
    assert commits.main(replay_arguments(repo, base)) == 1
    captured = capfd.readouterr()
    assert captured.out.splitlines()[0] == refused(
        feat, "tests/test_feature.py", test
    )
    assert captured.err == ""


def test_replay_fails_when_the_code_commit_removes_the_test(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Deleting the test is changing it."""
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    (repo.root / "tests" / "test_feature.py").unlink()
    by_person(repo, "fix: the feature", {"src/feature.py": "x = 1\n"})
    assert commits.main(replay_arguments(repo, base)) == 1
    assert "tests/test_feature.py changed between the test commit " in (
        capsys.readouterr().out
    )


def refused(code: str, changed: str, test: str) -> str:
    """The line for a pair whose tests, or the way they run, changed."""
    return (
        f'NOT red then green: {short(code)} "feat: the feature": {changed} '
        f'changed between the test commit {short(test)} "test: the feature" '
        "and this commit: the code must pass the tests as they were "
        "committed, under the same pytest settings"
    )


# A conftest.py that would turn every test green by skipping it.
SKIP_EVERY_TEST = """\
import pytest


def pytest_collection_modifyitems(items):
    for item in items:
        item.add_marker(pytest.mark.skip)
"""
# A pyproject.toml with pytest settings, and the same file with other
# tables changed and the pytest settings written another way.
PYPROJECT = """\
[project]
name = "example"
version = "1.0"

[tool.pytest]
testpaths = ["tests"]
addopts = ["-q"]
"""
PYPROJECT_EDITED = """\
[project]
name = "example"
version = "1.1"

# The same settings, in another order and layout.
[tool.pytest]
addopts = [ "-q" ]
testpaths = [
  "tests",
]

[tool.mypy]
strict = true
"""
SETTINGS = "the pytest settings in pyproject.toml"


def pair(
    repo: GitRepo, before: Mapping[str, str], after: Mapping[str, str | None]
) -> tuple[str, str, str]:
    """A test commit and a code commit, with other files in each.

    ``before`` goes into the test commit beside the test. ``after`` goes
    into the code commit beside the code, a path given ``None`` being
    removed. Returns the base, the test commit and the code commit.
    """
    base = start(repo)
    test = by_person(
        repo,
        "test: the feature",
        {"tests/test_feature.py": FEATURE_TEST, **before},
    )
    for path, text in after.items():
        if text is None:
            (repo.root / path).unlink()
    written = {path: text for path, text in after.items() if text is not None}
    code = by_person(
        repo, "feat: the feature", {"src/feature.py": "x = 1\n", **written}
    )
    return base, test, code


@pytest.mark.parametrize(
    ("before", "after", "changed"),
    [
        pytest.param(
            {},
            {"tests/conftest.py": SKIP_EVERY_TEST},
            "tests/conftest.py",
            id="a conftest.py under tests",
        ),
        pytest.param(
            {"tests/helpers.py": "x = 1\n"},
            {"tests/helpers.py": "x = 2\n"},
            "tests/helpers.py",
            id="a helper under tests",
        ),
        pytest.param(
            {},
            {"tests/data/expected.json": "{}\n"},
            "tests/data/expected.json",
            id="data under tests",
        ),
        pytest.param(
            {},
            {"conftest.py": SKIP_EVERY_TEST},
            "conftest.py",
            id="a conftest.py at the root",
        ),
        pytest.param(
            {"src/conftest.py": "\n"},
            {"src/conftest.py": None},
            "src/conftest.py",
            id="a conftest.py elsewhere, removed",
        ),
        pytest.param(
            {},
            {"pytest.ini": "[pytest]\naddopts = --collect-only\n"},
            "pytest.ini",
            id="pytest.ini",
        ),
        pytest.param(
            {},
            {".pytest.ini": "[pytest]\naddopts = --collect-only\n"},
            ".pytest.ini",
            id=".pytest.ini",
        ),
        pytest.param(
            {},
            {"pytest.toml": '[pytest]\naddopts = ["--collect-only"]\n'},
            "pytest.toml",
            id="pytest.toml",
        ),
        pytest.param(
            {},
            {".pytest.toml": '[pytest]\naddopts = ["--collect-only"]\n'},
            ".pytest.toml",
            id=".pytest.toml",
        ),
        pytest.param(
            {},
            {
                "pyproject.toml": (
                    '[tool.pytest.ini_options]\naddopts = "--collect-only"\n'
                )
            },
            SETTINGS,
            id="pyproject.toml added with ini_options",
        ),
        pytest.param(
            {"pyproject.toml": PYPROJECT},
            {
                "pyproject.toml": PYPROJECT.replace(
                    '["-q"]', '["-q", "--collect-only"]'
                )
            },
            SETTINGS,
            id="the tool.pytest table changed",
        ),
        pytest.param(
            {"pyproject.toml": PYPROJECT},
            {"pyproject.toml": None},
            SETTINGS,
            id="pyproject.toml removed",
        ),
        pytest.param(
            {"pyproject.toml": PYPROJECT},
            {"pyproject.toml": "[tool.pytest\n"},
            SETTINGS,
            id="pyproject.toml no longer TOML",
        ),
        pytest.param(
            {"pyproject.toml": PYPROJECT},
            {"pyproject.toml": 'tool = "pytest"\n'},
            SETTINGS,
            id="tool no longer a table",
        ),
        pytest.param(
            {},
            {
                "tests/conftest.py": SKIP_EVERY_TEST,
                "pytest.ini": "[pytest]\n",
                "conftest.py": SKIP_EVERY_TEST,
                "pyproject.toml": '[tool.pytest]\naddopts = ["-x"]\n',
            },
            f"conftest.py, pytest.ini, tests/conftest.py, {SETTINGS}",
            id="several at once",
        ),
    ],
)
def test_replay_refuses_a_pair_when_what_runs_the_tests_changes(
    repo: GitRepo,
    capfd: pytest.CaptureFixture[str],
    before: Mapping[str, str],
    after: Mapping[str, str | None],
    changed: str,
) -> None:
    """The tests, their helpers and pytest's settings stay as committed.

    Each of these changes, made by the code commit, could turn the test
    green without the code passing it: a conftest.py that skips every test,
    a settings file pytest reads before pyproject.toml, pytest options that
    only collect. Such a pair shows nothing, and nothing is run for it.
    """
    base, test, code = pair(repo, before, after)
    assert commits.main(replay_arguments(repo, base)) == 1
    captured = capfd.readouterr()
    assert captured.out.splitlines()[0] == refused(code, changed, test)
    assert captured.err == ""
    assert len(repo.git("worktree", "list").splitlines()) == 1


def test_replay_refuses_a_test_rewritten_on_a_merged_side_branch(
    repo: GitRepo, capfd: pytest.CaptureFixture[str]
) -> None:
    """What a side branch merged between the two commits changes counts too.

    The rewrite is an ordinary commit with a conventional subject, which
    the commit check passes, and the code commit itself changes no test.
    """
    base = start(repo)
    test = by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    repo.git("checkout", "--quiet", "-b", "side")
    by_person(
        repo, "test: tidy the feature test", {"tests/test_feature.py": "\n"}
    )
    repo.git("checkout", "--quiet", "main")
    repo.git("merge", "--quiet", "--no-ff", "-m", "Merge branch 'side'", "side")
    code = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    assert problems(repo, base) == []
    assert commits.main(replay_arguments(repo, base)) == 1
    captured = capfd.readouterr()
    assert captured.out.splitlines()[0] == refused(
        code, "tests/test_feature.py", test
    )
    assert captured.err == ""


@pytest.mark.parametrize(
    ("before", "after"),
    [
        pytest.param(
            {"pyproject.toml": PYPROJECT},
            {"pyproject.toml": PYPROJECT_EDITED},
            id="pyproject.toml edited beside the pytest settings",
        ),
        pytest.param(
            {},
            {"pyproject.toml": '[project]\nname = "example"\n'},
            id="pyproject.toml added without pytest settings",
        ),
        pytest.param(
            {},
            {"docs/conftest.md": "x\n", "src/pytest_ini.py": "x = 1\n"},
            id="names that only look alike",
        ),
    ],
)
def test_replay_lets_the_code_commit_change_everything_else(
    repo: GitRepo,
    capsys: pytest.CaptureFixture[str],
    before: Mapping[str, str],
    after: Mapping[str, str | None],
) -> None:
    """pyproject.toml is compared by its pytest settings, not as a file.

    A code commit may change the project's metadata or another tool's
    settings, and may write the pytest settings another way.
    """
    base, _, code = pair(repo, before, after)
    assert commits.main(replay_arguments(repo, base)) == 0
    assert capsys.readouterr().out.startswith(
        f'red then green: {short(code)} "feat: the feature": '
    )


def test_replay_fails_for_code_without_a_test_commit(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """No test commit means no evidence."""
    base = start(repo)
    by_person(repo, "docs: explain")
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    assert commits.main(replay_arguments(repo, base)) == 1
    assert capsys.readouterr().out.splitlines()[0] == (
        f'NOT red then green: {short(feat)} "feat: the feature": no test: '
        "commit comes directly before it"
    )


def test_replay_fails_when_the_test_commit_has_no_test_file(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Helpers, data and deleted tests are not tests that can be run."""
    base = by_person(repo, "chore: start", {"tests/test_old.py": "\n"})
    (repo.root / "tests" / "test_old.py").unlink()
    test = by_person(
        repo,
        "test: only helpers",
        {
            "tests/conftest.py": "\n",
            "tests/data/test_data.json": "{}\n",
            "tests/helpers.py": "\n",
            "docs/test_notes.py": "\n",
        },
    )
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    assert commits.main(replay_arguments(repo, base)) == 1
    assert capsys.readouterr().out.splitlines()[0] == (
        f'NOT red then green: {short(feat)} "feat: the feature": the test '
        f'commit {short(test)} "test: only helpers" adds or changes no test '
        "file under tests/"
    )


def test_the_test_files_are_those_added_or_changed_under_tests() -> None:
    """``test_*.py`` and ``*_test.py``, at any depth below tests/."""
    commit = make(
        "test: many",
        changes=[
            ("A", "tests/test_new.py"),
            ("M", "tests/unit/cli/test_main.py"),
            ("A", "tests/devtools/commits_test.py"),
            ("D", "tests/test_removed.py"),
            ("A", "tests/conftest.py"),
            ("A", "tests/unit/helpers.py"),
            ("M", "tests/data/test_vectors.json"),
            ("A", "src/weightstamp/test_inside.py"),
            ("A", "test_at_root.py"),
        ],
    )
    assert commit.test_files == [
        "tests/test_new.py",
        "tests/unit/cli/test_main.py",
        "tests/devtools/commits_test.py",
    ]


def test_replay_runs_every_test_file_of_the_test_commit(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """All the files go to one run of the command, at each commit."""
    runner = (
        "import runpy, sys; "
        "[runpy.run_path(path, run_name='__main__') for path in sys.argv[1:]]"
    )
    base = start(repo)
    by_person(
        repo,
        "test: two files",
        {"tests/test_a.py": "\n", "tests/sub/test_feature.py": FEATURE_TEST},
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    command = shlex.join([sys.executable, "-c", runner])
    assert commits.main(replay_arguments(repo, base, command)) == 0
    assert "tests/sub/test_feature.py tests/test_a.py: exit status 1 at" in (
        capsys.readouterr().out
    )


def test_replay_covers_every_pair_and_skips_other_commits(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """One line per code commit; documents and lone tests are not replayed."""
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    by_person(repo, "feat: describe it", {"docs/feature.md": "x\n"})
    by_person(repo, "test: more cover", {"tests/test_more.py": "\n"})
    by_person(repo, "refactor: tidy", {"src/feature.py": "x = 2\n"})
    by_person(repo, "test: already there", {"tests/test_there.py": "\n"})
    by_person(repo, "fix: mend", {"devtools/tool.py": "x = 1\n"})
    second = FEATURE_TEST.replace("feature.py", "second.py")
    by_person(repo, "test: the second", {"tests/test_second.py": second})
    by_person(repo, "feat: the second", {"src/second.py": "x = 1\n"})
    assert commits.main(replay_arguments(repo, base)) == 1
    output = capsys.readouterr().out.splitlines()
    assert len(output) == 4
    assert output[0].startswith("red then green: ")
    assert output[1].startswith("NOT red then green: ")
    assert output[2].startswith("red then green: ")
    assert output[3].startswith("commits: 3 feat or fix commit(s) on code")
    assert output[3].endswith("not every one shows red then green")


def test_replay_with_nothing_to_replay_passes(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """A range without code commits has nothing to show and nothing wrong."""
    base = start(repo)
    by_person(repo, "docs: explain", {"docs/x.md": "x\n"})
    assert commits.main(replay_arguments(repo, base)) == 0
    assert capsys.readouterr().out == (
        f"commits: no feat or fix commit changes code in {base}..HEAD: "
        "nothing to replay\n"
    )


def test_replay_uses_uv_and_pytest_by_default(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without ``--command`` the locked test runner is used.

    It runs first at the test commit and then at the code commit, and
    without the coverage threshold, which a few test files cannot meet.
    """
    base = start(repo)
    test = by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    feat = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    runs: list[tuple[str, list[str]]] = []
    results = iter([1, 0])

    def record(
        root: pathlib.Path, revision: str, command: Sequence[str]
    ) -> int:
        assert root == repo.root
        runs.append((revision, list(command)))
        return next(results)

    monkeypatch.setattr(commits, "_run_at", record)
    arguments = [
        "replay",
        "--root",
        str(repo.root),
        "--base",
        base,
        "--head",
        feat,
    ]
    assert commits.main(arguments) == 0
    default = "uv run --locked pytest -q --no-cov"
    expected = [*shlex.split(default), "tests/test_feature.py"]
    assert runs == [(test, expected), (feat, expected)]
    assert default == commits.DEFAULT_COMMAND


def test_replay_cannot_run_a_command_that_does_not_exist(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """Exit status 2 - not "red" - when the command cannot be started."""
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    arguments = replay_arguments(repo, base, "no-such-command-anywhere --flag")
    assert commits.main(arguments) == 2
    assert capsys.readouterr().err.startswith(
        "commits: cannot run no-such-command-anywhere --flag tests/"
    )
    assert len(repo.git("worktree", "list").splitlines()) == 1


def test_the_signals_that_ask_the_replay_to_stop() -> None:
    """SIGTERM everywhere, and SIGHUP where the platform has it."""
    expected = ["SIGTERM"] + ["SIGHUP"] * hasattr(signal, "SIGHUP")
    assert [signum.name for signum in commits.STOP_SIGNALS] == expected


# What signal.getsignal gives and signal.signal takes.
Handler = (
    Callable[[int, types.FrameType | None], Any] | int | signal.Handlers | None
)


def callers_handler(signum: int, frame: types.FrameType | None) -> None:
    """A handler the caller of the replay set, which must come back."""
    raise AssertionError(f"the caller's handler ran for signal {signum}")


@pytest.fixture
def stop_handlers() -> Iterator[Callable[[Handler], None]]:
    """Sets the handler of every stop signal; the old ones come back after.

    Under pytest every stop signal starts at its default, so a test that
    only compared with what it found would not notice a replay that put
    the default back instead of what the caller had set.
    """
    saved = {
        signum: signal.getsignal(signum) for signum in commits.STOP_SIGNALS
    }

    def install(handler: Handler) -> None:
        for signum in commits.STOP_SIGNALS:
            signal.signal(signum, handler)

    yield install
    for signum, handler in saved.items():
        signal.signal(signum, signal.SIG_DFL if handler is None else handler)


def handlers() -> list[Handler]:
    """The handler of each stop signal, as it is now."""
    return [signal.getsignal(signum) for signum in commits.STOP_SIGNALS]


STAND_IN = "stand-in-for-the-test-command"


class StandIn:
    """The test command's process, in place of what subprocess.Popen makes.

    ``communicate`` raises a signal in the replay, as if it came while the
    command ran, and then gives the command's result: it fails until the
    feature exists. Asked to end, it does, unless it is ``stubborn``: then
    the wait for it runs out of time. ``calls`` records what the replay
    asked of it; ``worktrees`` and ``handler`` are the number of worktrees
    and the signal's handler when it was started.
    """

    def __init__(
        self,
        cwd: pathlib.Path,
        signum: signal.Signals,
        stubborn: bool,
        worktrees: int,
    ) -> None:
        """Starts the stand-in in ``cwd``."""
        self.cwd = cwd
        self.signum = signum
        self.stubborn = stubborn
        self.worktrees = worktrees
        self.handler = signal.getsignal(signum)
        self.calls: list[str] = []
        self.returncode: int | None = None

    def __enter__(self) -> "StandIn":
        """Gives the process to the ``with`` statement."""
        return self

    def __exit__(self, *exc_info: object) -> None:
        """Closes the process's pipes, as Popen does on the way out."""
        self.calls.append("closed")

    def communicate(self) -> tuple[str, None]:
        """Raises the signal, then gives the output and the status."""
        self.calls.append("communicate")
        signal.raise_signal(self.signum)
        done = (self.cwd / "src" / "feature.py").is_file()
        self.returncode = 0 if done else 1
        return "ran\n", None

    def terminate(self) -> None:
        """Records a request to end."""
        self.calls.append("terminate")

    def wait(self, timeout: float | None = None) -> int:
        """Records the wait, which runs out of time if ``stubborn``."""
        self.calls.append(f"wait {timeout}")
        if self.stubborn:
            raise subprocess.TimeoutExpired(STAND_IN, timeout or 0)
        return 1

    def kill(self) -> None:
        """Records a kill."""
        self.calls.append("kill")


class StoppedAgain(StandIn):
    """A stand-in during whose wait to end the signal comes once more."""

    def wait(self, timeout: float | None = None) -> int:
        """Records the wait, and raises the signal again during it."""
        self.calls.append(f"wait {timeout}")
        signal.raise_signal(self.signum)
        return 1


def signal_during_the_command(
    monkeypatch: pytest.MonkeyPatch,
    repo: GitRepo,
    signum: signal.Signals,
    stubborn: bool = False,
    stand_in: type[StandIn] = StandIn,
) -> list[StandIn]:
    """Raises ``signum`` in the replay while the stand-in command runs.

    Returns the list to which each run of the stand-in is added.
    """
    started: list[StandIn] = []
    real = subprocess.Popen

    def popen(command: Sequence[str], **options: Any) -> Any:
        if command[0] != STAND_IN:
            return real(command, **options)
        worktrees = len(repo.git("worktree", "list").splitlines())
        cwd = pathlib.Path(options["cwd"])
        started.append(stand_in(cwd, signum, stubborn, worktrees))
        return started[-1]

    monkeypatch.setattr(subprocess, "Popen", popen)
    return started


def test_the_test_command_has_a_few_seconds_to_end() -> None:
    """Asked to stop, the replay waits that long before it kills it."""
    assert commits.GRACE_SECONDS == 5


@pytest.mark.parametrize(
    "stubborn",
    [
        pytest.param(False, id="it ends when asked"),
        pytest.param(True, id="it does not end in time"),
    ],
)
@pytest.mark.parametrize(
    "signum", commits.STOP_SIGNALS, ids=lambda signum: signum.name
)
def test_a_request_to_stop_still_removes_the_worktree(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    stop_handlers: Callable[[Handler], None],
    signum: signal.Signals,
    stubborn: bool,
) -> None:
    """A signal that asks the replay to stop does not skip its cleanup.

    Left to itself such a signal ends the process where it stands, and the
    worktree, with whatever the test command installed in it, stays
    registered and on disk. The replay turns the signal into an exit, with
    the status a shell gives a process ended by that signal, so the
    worktree is removed on the way out. Here the signal arrives while the
    test command runs: the command is asked to end, given a few seconds,
    and then killed, before the worktree goes. The caller's own handlers
    are put back afterwards, the very same objects.
    """
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(callers_handler)
    started = signal_during_the_command(monkeypatch, repo, signum, stubborn)
    with pytest.raises(SystemExit) as raised:
        commits.main(replay_arguments(repo, base, STAND_IN))
    assert raised.value.code == 128 + signum
    assert [(run.worktrees, run.calls) for run in started] == [
        (
            2,
            [
                "communicate",
                "terminate",
                f"wait {commits.GRACE_SECONDS}",
                "kill",
                "closed",
            ],
        )
    ]
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert all(handler is callers_handler for handler in handlers())


@pytest.mark.parametrize(
    "signum", commits.STOP_SIGNALS, ids=lambda signum: signum.name
)
def test_a_second_request_to_stop_does_not_skip_the_kill(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    stop_handlers: Callable[[Handler], None],
    signum: signal.Signals,
) -> None:
    """A request to stop during the wait for the command still ends in a kill.

    Without the kill, leaving the process's ``with`` block would wait for
    it with no time limit, and a command that ignores the request to end
    would hold the replay up for as long as it ran.
    """
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(callers_handler)
    started = signal_during_the_command(
        monkeypatch, repo, signum, stand_in=StoppedAgain
    )
    with pytest.raises(SystemExit) as raised:
        commits.main(replay_arguments(repo, base, STAND_IN))
    assert raised.value.code == 128 + signum
    assert [run.calls for run in started] == [
        [
            "communicate",
            "terminate",
            f"wait {commits.GRACE_SECONDS}",
            "kill",
            "closed",
        ]
    ]
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert all(handler is callers_handler for handler in handlers())


def test_a_request_to_stop_ends_a_real_test_command(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    stop_handlers: Callable[[Handler], None],
) -> None:
    """The test command, a real process here, has ended when the replay has.

    It is asked to end first, and killed only after the wait.
    """
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(callers_handler)
    real = subprocess.Popen
    calls: list[str] = []

    class Sleeping(subprocess.Popen[str]):
        """A test command that would sleep for a minute."""

        def communicate(
            self, input: str | None = None, timeout: float | None = None
        ) -> tuple[str, str]:
            signal.raise_signal(signal.SIGTERM)
            return super().communicate(input, timeout)

        def terminate(self) -> None:
            calls.append("terminate")
            super().terminate()

        def kill(self) -> None:
            calls.append("kill")
            super().kill()

    started: list[Sleeping] = []

    def popen(command: Sequence[str], **options: Any) -> Any:
        if command[0] != STAND_IN:
            return real(command, **options)
        sleep = [sys.executable, "-c", "import time; time.sleep(60)"]
        started.append(Sleeping(sleep, **options))
        return started[-1]

    monkeypatch.setattr(subprocess, "Popen", popen)
    with pytest.raises(SystemExit) as raised:
        commits.main(replay_arguments(repo, base, STAND_IN))
    assert raised.value.code == 128 + signal.SIGTERM
    assert calls == ["terminate", "kill"]
    assert [process.poll() is not None for process in started] == [True]
    assert len(repo.git("worktree", "list").splitlines()) == 1


@pytest.mark.parametrize(
    ("registered", "locked"),
    [
        pytest.param(False, False, id="before Git has registered it"),
        pytest.param(True, False, id="once Git has registered it"),
        pytest.param(True, True, id="while Git still holds it locked"),
    ],
)
def test_a_request_to_stop_while_the_worktree_is_added_removes_it(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    stop_handlers: Callable[[Handler], None],
    registered: bool,
    locked: bool,
) -> None:
    """The cleanup starts before ``git worktree add`` does.

    A stop that arrives while Git adds the worktree leaves no registration
    behind, whether or not Git had made one. Git locks a worktree while it
    adds it, and a locked one is removed too. Nothing is run.
    """
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(callers_handler)
    real = _git.run

    def run(arguments: Sequence[str], cwd: pathlib.Path) -> str:
        if list(arguments[:2]) != ["worktree", "add"]:
            return real(arguments, cwd)
        if registered:
            real(arguments, cwd)
        if locked:
            lock = ["worktree", "lock", "--reason", "initializing"]
            real([*lock, arguments[3]], cwd)
        signal.raise_signal(signal.SIGTERM)
        raise AssertionError("not reached")

    monkeypatch.setattr(_git, "run", run)
    with pytest.raises(SystemExit) as raised:
        commits.main(replay_arguments(repo, base, STAND_IN))
    assert raised.value.code == 128 + signal.SIGTERM
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert all(handler is callers_handler for handler in handlers())


def test_a_worktree_that_cannot_be_removed_is_reported(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Only a worktree Git does not know is let go without a word."""
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    real = _git.run

    def run(arguments: Sequence[str], cwd: pathlib.Path) -> str:
        if list(arguments[:2]) == ["worktree", "remove"]:
            raise _git.GitError("git worktree remove failed: disk on fire")
        return real(arguments, cwd)

    monkeypatch.setattr(_git, "run", run)
    assert commits.main(replay_arguments(repo, base)) == 2
    assert capsys.readouterr().err.endswith(
        "commits: git worktree remove failed: disk on fire\n"
    )


@pytest.fixture
def interrupt_handler() -> Iterator[Callable[[Handler], None]]:
    """Sets the handler of SIGINT, Ctrl-C's signal; the old one comes back."""
    saved = signal.getsignal(signal.SIGINT)

    def install(handler: Handler) -> None:
        signal.signal(signal.SIGINT, handler)

    yield install
    signal.signal(signal.SIGINT, signal.SIG_DFL if saved is None else saved)


def signal_as_the_worktree_is_removed(
    monkeypatch: pytest.MonkeyPatch, signum: signal.Signals
) -> None:
    """Raises ``signum`` in the replay as it asks Git to remove a worktree.

    Git then removes it all the same: what a request to stop does to Git's
    own process is not the replay's to decide, and here Git is not asked.
    """
    real = _git.run

    def run(arguments: Sequence[str], cwd: pathlib.Path) -> str:
        if list(arguments[:2]) == ["worktree", "remove"]:
            signal.raise_signal(signum)
        return real(arguments, cwd)

    monkeypatch.setattr(_git, "run", run)


@pytest.mark.parametrize(
    "signum", commits.STOP_SIGNALS, ids=lambda signum: signum.name
)
def test_a_request_to_stop_while_the_worktree_is_removed_waits(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    stop_handlers: Callable[[Handler], None],
    signum: signal.Signals,
) -> None:
    """A stop signal that comes while Git removes the worktree is put off.

    Taken at once, it would end the removal part-way, and the worktree
    would stay registered after its directory had gone. The replay lets the
    removal finish and then exits with the signal's status. The handlers
    are put back afterwards, the very same objects, SIGINT's included.
    """
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(callers_handler)
    interrupt = signal.getsignal(signal.SIGINT)
    signal_as_the_worktree_is_removed(monkeypatch, signum)
    with pytest.raises(SystemExit) as raised:
        commits.main(replay_arguments(repo, base))
    assert raised.value.code == 128 + signum
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert all(handler is callers_handler for handler in handlers())
    assert signal.getsignal(signal.SIGINT) is interrupt


def test_ctrl_c_while_the_worktree_is_removed_waits(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ctrl-C that comes while Git removes the worktree is put off as well.

    Once the worktree is gone, it raises KeyboardInterrupt, as it would
    have, and SIGINT has its handler back. A Ctrl-C typed at a terminal
    reaches Git's own process too, which this cannot change.
    """
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    interrupt = signal.getsignal(signal.SIGINT)
    signal_as_the_worktree_is_removed(monkeypatch, signal.SIGINT)
    with pytest.raises(KeyboardInterrupt):
        commits.main(replay_arguments(repo, base))
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert signal.getsignal(signal.SIGINT) is interrupt


@pytest.mark.parametrize(
    "signum",
    [*commits.STOP_SIGNALS, signal.SIGINT],
    ids=lambda signum: signum.name,
)
def test_an_ignored_signal_while_the_worktree_is_removed_stays_ignored(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stop_handlers: Callable[[Handler], None],
    interrupt_handler: Callable[[Handler], None],
    signum: signal.Signals,
) -> None:
    """Putting a signal off does not take away that it is ignored.

    A replay run under ``nohup``, or as a background job of a shell that
    does not control jobs, which starts it with SIGINT ignored, finishes
    as if the signal had not come.
    """
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(signal.SIG_IGN)
    interrupt_handler(signal.SIG_IGN)
    signal_as_the_worktree_is_removed(monkeypatch, signum)
    assert commits.main(replay_arguments(repo, base)) == 0
    assert capsys.readouterr().out.startswith("red then green: ")
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert all(handler is signal.SIG_IGN for handler in handlers())
    assert signal.getsignal(signal.SIGINT) is signal.SIG_IGN


@pytest.mark.parametrize(
    "signum", commits.STOP_SIGNALS, ids=lambda signum: signum.name
)
def test_an_ignored_stop_signal_does_not_stop_the_replay(
    repo: GitRepo,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    stop_handlers: Callable[[Handler], None],
    signum: signal.Signals,
) -> None:
    """A signal the caller ignores stays ignored, as under ``nohup``.

    ``nohup`` starts a command with SIGHUP ignored, so that it outlives the
    terminal; a replay started that way must not be stopped by a hangup.
    The replay leaves such a signal alone while it runs and finishes as if
    the signal had not come.
    """
    base = start(repo)
    by_person(repo, "test: the feature", {"tests/test_feature.py": "\n"})
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(signal.SIG_IGN)
    started = signal_during_the_command(monkeypatch, repo, signum)
    assert commits.main(replay_arguments(repo, base, STAND_IN)) == 0
    assert capsys.readouterr().out.startswith("red then green: ")
    assert [(run.worktrees, run.handler, run.calls) for run in started] == [
        (2, signal.SIG_IGN, ["communicate", "closed"]),
        (2, signal.SIG_IGN, ["communicate", "closed"]),
    ]
    assert len(repo.git("worktree", "list").splitlines()) == 1
    assert all(handler is signal.SIG_IGN for handler in handlers())


@pytest.mark.parametrize(
    "handler",
    [
        pytest.param(callers_handler, id="a handler of the caller's"),
        pytest.param(signal.SIG_IGN, id="ignored"),
    ],
)
def test_the_signal_handlers_are_put_back_after_each_run(
    repo: GitRepo, stop_handlers: Callable[[Handler], None], handler: Handler
) -> None:
    """Outside a run of the test command the process is as it was."""
    base = start(repo)
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    stop_handlers(handler)
    assert commits.main(replay_arguments(repo, base)) == 0
    assert all(after is handler for after in handlers())


@pytest.mark.parametrize(
    "command",
    [
        pytest.param("", id="empty"),
        pytest.param("   ", id="blank"),
        pytest.param("python 'unclosed", id="unbalanced quote"),
    ],
)
def test_replay_refuses_a_command_it_cannot_read(
    repo: GitRepo, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    """An empty or malformed ``--command`` is a usage error."""
    base = start(repo)
    with pytest.raises(SystemExit) as raised:
        commits.main(replay_arguments(repo, base, command))
    assert raised.value.code == 2
    assert "--command" in capsys.readouterr().err


# --- merge sign-off ---


@pytest.mark.parametrize(
    "trailers",
    [
        pytest.param([SIGNED_OFF], id="a person"),
        pytest.param(
            ["Signed-off-by: Grace Hopper <grace@users.noreply.github.com>"],
            id="a person with a GitHub address",
        ),
        pytest.param(
            ["Signed-off-by: dependabot[bot] <support@github.com>", SIGNED_OFF],
            id="a bot and a person",
        ),
        pytest.param(
            [
                "Signed-off-by: Claude <noreply@anthropic.com>",
                ASSISTED,
                SIGNED_OFF,
            ],
            id="the assistant and a person",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <ada.bot@example.org>"],
            id="an address that only ends in bot",
        ),
    ],
)
def test_a_merge_with_a_persons_sign_off_passes(
    trailers: Sequence[str],
) -> None:
    """One sign-off of a person is what the merge must carry."""
    merge = make("Merge pull request #1", trailers=trailers, parents=["a", "b"])
    assert commits.merge_signoff_problem(merge) is None


@pytest.mark.parametrize(
    ("trailers", "found"),
    [
        pytest.param([], "none", id="no trailer"),
        pytest.param([ASSISTED], "none", id="only Assisted-by"),
        pytest.param(
            ["Signed-off-by: dependabot[bot] <support@github.com>"],
            "dependabot[bot] <support@github.com>",
            id="a bot",
        ),
        pytest.param(
            ["Signed-off-by: Claude <noreply@anthropic.com>"],
            "Claude <noreply@anthropic.com>",
            id="the assistant",
        ),
        pytest.param(
            ["Signed-off-by: Somebody <NoReply@Anthropic.com>"],
            "Somebody <NoReply@Anthropic.com>",
            id="the assistant's address under another name",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester"], "Ada Tester", id="no e-mail address"
        ),
        pytest.param(
            [
                "Signed-off-by: github-actions[bot] <a@b.example>",
                "Signed-off-by: Claude <noreply@anthropic.com>",
            ],
            "github-actions[bot] <a@b.example>; Claude <noreply@anthropic.com>",
            id="a bot and the assistant",
        ),
        pytest.param(["Signed-off-by: <>"], "<>", id="nothing at all"),
        pytest.param(["Signed-off-by: x <>"], "x <>", id="an empty address"),
        pytest.param(
            ["Signed-off-by: <ada@example.org>"],
            "<ada@example.org>",
            id="no name",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <not-an-address>"],
            "Ada Tester <not-an-address>",
            id="an address without an at sign",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <@example.org>"],
            "Ada Tester <@example.org>",
            id="nothing before the at sign",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <ada@>"],
            "Ada Tester <ada@>",
            id="nothing after the at sign",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <ada @example.org>"],
            "Ada Tester <ada @example.org>",
            id="a space in the address",
        ),
        pytest.param(
            ["Signed-off-by: GitHub <noreply@github.com>"],
            "GitHub <noreply@github.com>",
            id="GitHub's own address",
        ),
        pytest.param(
            ["Signed-off-by: Somebody <NoReply@GitHub.com>"],
            "Somebody <NoReply@GitHub.com>",
            id="GitHub's own address under another name",
        ),
        pytest.param(
            [
                "Signed-off-by: dependabot "
                "<49699333+dependabot[bot]@users.noreply.github.com>"
            ],
            "dependabot <49699333+dependabot[bot]@users.noreply.github.com>",
            id="a bot's address under a person's name",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <1+Some-App[Bot]@example.org>"],
            "Ada Tester <1+Some-App[Bot]@example.org>",
            id="a bot's address in another case",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <ada@example.org extra>"],
            "Ada Tester <ada@example.org extra>",
            id="text after the address",
        ),
        pytest.param(
            ["Signed-off-by: Ada Tester <ada@example.org@example.net>"],
            "Ada Tester <ada@example.org@example.net>",
            id="two at signs",
        ),
    ],
)
def test_a_merge_without_a_persons_sign_off_fails(
    trailers: Sequence[str], found: str
) -> None:
    """A bot's or the assistant's sign-off is not a person's.

    Nor is one whose address is a bot's, whatever its name, or whose
    address is not a whole address, from the first character to the last.
    """
    merge = make("Merge pull request #1", trailers=trailers, parents=["a", "b"])
    assert commits.merge_signoff_problem(merge) == (
        '0123456789ab "Merge pull request #1": no Signed-off-by: trailer of a '
        f"person (found: {found}); a merge on main carries the sign-off of "
        "the person who merged it (ADR 0010)"
    )


def test_merge_signoff_reads_the_merge_commit(
    repo: GitRepo, capsys: pytest.CaptureFixture[str]
) -> None:
    """A real merge commit is read from the repository.

    Exit status 1 without a sign-off; exit status 0 once the person who
    merged has signed off.
    """
    start(repo)
    repo.git("checkout", "--quiet", "-b", "work")
    by_assistant(repo, "docs: assisted work", {"docs/w.md": "w\n"})
    repo.git("checkout", "--quiet", "main")
    repo.git(
        "merge", "--quiet", "--no-ff", "-m", "Merge pull request #1", "work"
    )
    unsigned = repo.head()
    arguments = ["merge-signoff", "--root", str(repo.root), "--commit"]
    assert commits.main([*arguments, unsigned]) == 1
    assert capsys.readouterr().out.startswith(
        f'{short(unsigned)} "Merge pull request #1": no Signed-off-by: trailer'
    )
    repo.git(
        "commit",
        "--quiet",
        "--amend",
        "-m",
        "Merge pull request #1",
        "-m",
        SIGNED_OFF,
    )
    signed = repo.head()
    assert commits.load_commit(repo.root, signed).is_merge
    assert commits.main([*arguments, "HEAD"]) == 0
    assert capsys.readouterr().out == (
        f'commits: {short(signed)} "Merge pull request #1" carries a person\'s '
        "sign-off\n"
    )


# --- either object format ---


@pytest.mark.parametrize("object_format", ["sha1", "sha256"])
def test_the_gates_work_with_either_object_format(
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    object_format: str,
) -> None:
    """Nothing depends on the length of an object name."""
    repo = GitRepo(tmp_path / object_format, object_format)
    base = start(repo)
    assert len(base) == {"sha1": 40, "sha256": 64}[object_format]
    by_person(
        repo, "test: the feature", {"tests/test_feature.py": FEATURE_TEST}
    )
    head = by_person(repo, "feat: the feature", {"src/feature.py": "x = 1\n"})
    span = ["--root", str(repo.root), "--base", base, "--head", head]
    assert commits.main(["check", *span]) == 0
    assert commits.main(["replay", *span, "--command", PYTHON]) == 0
    assert (
        commits.main(
            ["merge-signoff", "--root", str(repo.root), "--commit", head]
        )
        == 0
    )
    assert f"red then green: {short(head)} " in capsys.readouterr().out


def test_the_module_runs_as_a_script(
    repo: GitRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``python -m devtools.commits`` exits with the status of ``main``."""
    start(repo)
    repo.commit("docs: unsigned")
    monkeypatch.chdir(repo.root)
    monkeypatch.setattr(
        sys, "argv", ["commits", "merge-signoff", "--commit", "HEAD"]
    )
    monkeypatch.delitem(sys.modules, "devtools.commits")
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("devtools.commits", run_name="__main__")
    assert raised.value.code == 1
