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

"""Tests that ``ci-gate`` needs every other job of ``ci.yml`` (ADR 0001).

``ci-gate`` is the one check that branch protection requires. It can only
judge the jobs it needs: a job that is added to the workflow and left out
of its ``needs`` list can fail on a pull request without stopping the merge,
and nothing on GitHub says so.

No YAML parser is among the locked tools, so the workflow is read line by
line, and strictly. ``jobs:`` must be a block mapping, and every line under
it at two spaces of indentation, other than a blank line or a comment, is
a job key. The reader takes a key plain or quoted, with spaces before or
after the colon and with a comment after it; any other line at that depth
or less, a flow mapping among them, stops the test with the line's number
instead of leaving a job unseen. The needed jobs are read as a block list under
``ci-gate``; written any other way, they are not found and the test fails.
The reader is tested on samples first.
"""

import pathlib
import re

import pytest


# What may follow a key's colon on its line: nothing, or white space and
# then perhaps a comment. YAML needs the white space before a `#`.
_AFTER_COLON = r"[ \t]*:(?:[ \t]+(?:#.*)?)?"
# `jobs:` at the start of a line, its key plain or quoted.
_JOBS_KEY = re.compile(r"""(["']?)jobs\1[ \t]*:""")
# ... with nothing after it but white space and a comment.
_JOBS_BLOCK = re.compile(r"""(["']?)jobs\1""" + _AFTER_COLON)
# A job key at two spaces: a job's name holds letters, digits, `_` and `-`,
# and starts with a letter or `_`.
_JOB = re.compile(r"""  (["']?)([A-Za-z_][A-Za-z0-9_-]*)\1""" + _AFTER_COLON)
_NEEDED = re.compile(r"      - ([A-Za-z0-9_-]+)")

_SAMPLE = """\
name: Sample

on:
  pull_request:

jobs:
  first:
    runs-on: somewhere
    steps:
      - name: A step
        run: echo first

  second:
    needs:
      - first
    runs-on: somewhere

  ci-gate:
    if: always()
    needs:
      - first
      - second
    runs-on: somewhere
    steps:
      - name: Judge
        run: echo judged
"""

# The body of a job added before the gate and left out of its `needs`.
_EXTRA = """\
    runs-on: somewhere
    steps:
      - run: exit 1

"""


def _is_content(line: str) -> bool:
    """Whether a line holds more than white space and a comment."""
    text = line.strip()
    return bool(text) and not text.startswith("#")


def _job_blocks(workflow: str) -> list[tuple[str, list[str]]]:
    """Returns each job's name and the lines below its key, in file order.

    Raises:
        ValueError: if there is not exactly one ``jobs:`` key, if it is not
            written as a block mapping, or if a line under it at two spaces
            or fewer is not a job key that this reader understands.
    """
    lines = workflow.splitlines()
    top = [
        number
        for number, line in enumerate(lines)
        if _is_content(line) and not line[0].isspace()
    ]
    heads = [number for number in top if _JOBS_KEY.match(lines[number])]
    if len(heads) != 1:
        raise ValueError(f"{len(heads)} top-level `jobs:` keys, not one")
    (head,) = heads
    if _JOBS_BLOCK.fullmatch(lines[head]) is None:
        raise ValueError(
            f"line {head + 1}: `jobs:` is not a block mapping: {lines[head]!r}"
        )
    end = next((number for number in top if number > head), len(lines))

    keys = []
    for number in range(head + 1, end):
        line = lines[number]
        if not _is_content(line) or len(line) - len(line.lstrip(" ")) > 2:
            continue
        found = _JOB.fullmatch(line)
        if found is None:
            raise ValueError(
                f"line {number + 1} is not a job key this test can read: "
                f"{line!r}"
            )
        keys.append((number, found.group(2)))

    ends = [number for number, _ in keys[1:]] + [end]
    return [
        (name, lines[number + 1 : after])
        for (number, name), after in zip(keys, ends, strict=True)
    ]


def _jobs(workflow: str) -> list[str]:
    """Returns the names of a workflow's jobs, in file order."""
    return [name for name, _ in _job_blocks(workflow)]


def _gate(workflow: str) -> list[str]:
    """Returns the lines of the job ``ci-gate``, below its key."""
    (block,) = [
        lines for name, lines in _job_blocks(workflow) if name == "ci-gate"
    ]
    return block


def _needed_by_the_gate(workflow: str) -> list[str]:
    """Returns the jobs that ``ci-gate`` lists under ``needs``."""
    gate = _gate(workflow)
    needed = []
    for line in gate[gate.index("    needs:") + 1 :]:
        found = _NEEDED.fullmatch(line)
        if found is None:
            break
        needed.append(found.group(1))
    return needed


def _with_extra_job(key_line: str) -> str:
    """Returns the sample with a job added under a key line as given."""
    return _SAMPLE.replace("  ci-gate:\n", f"{key_line}\n{_EXTRA}  ci-gate:\n")


@pytest.fixture
def workflow(repository_root: pathlib.Path) -> str:
    """Returns the text of the workflow that holds ``ci-gate``."""
    path = repository_root / ".github" / "workflows" / "ci.yml"
    return path.read_text(encoding="utf-8")


def test_the_reader_finds_jobs_and_needs_in_a_sample() -> None:
    """The line-by-line reading is right on a workflow of known content."""
    assert _jobs(_SAMPLE) == ["first", "second", "ci-gate"]
    assert _needed_by_the_gate(_SAMPLE) == ["first", "second"]


def test_the_reader_notices_a_job_the_gate_does_not_need() -> None:
    """A job added without a line under ``needs`` shows as a difference."""
    forgotten = _SAMPLE.replace("      - second\n", "")
    assert _jobs(forgotten) == ["first", "second", "ci-gate"]
    assert _needed_by_the_gate(forgotten) == ["first"]


@pytest.mark.parametrize(
    ("key_line", "name"),
    [
        ("  extra:", "extra"),
        ("  extra:  # a new check", "extra"),
        ("  extra: ", "extra"),
        ("  extra :", "extra"),
        ('  "extra":', "extra"),
        ("  'extra':", "extra"),
        ('  "extra" :  # a new check', "extra"),
        ("  _extra_2:", "_extra_2"),
    ],
    ids=[
        "plain",
        "trailing-comment",
        "trailing-space",
        "space-before-colon",
        "double-quoted",
        "single-quoted",
        "quoted-with-comment",
        "underscore-and-digit",
    ],
)
def test_the_reader_sees_a_job_key_however_it_is_written(
    key_line: str, name: str
) -> None:
    """A job is found under any key line YAML reads as that job's name."""
    added = _with_extra_job(key_line)

    assert _jobs(added) == ["first", "second", name, "ci-gate"]
    assert _needed_by_the_gate(added) == ["first", "second"]


@pytest.mark.parametrize(
    ("workflow_text", "message"),
    [
        (
            _SAMPLE.replace(
                "  ci-gate:\n", "  extra: {runs-on: somewhere}\n  ci-gate:\n"
            ),
            "line 18 is not a job key this test can read: "
            "'  extra: {runs-on: somewhere}'",
        ),
        (
            _SAMPLE.replace("  first:\n", "  {first: {}}\n  first:\n"),
            "line 7 is not a job key this test can read: '  {first: {}}'",
        ),
        (
            _SAMPLE.replace("jobs:\n", "jobs: {extra: {}}\nother:\n"),
            "line 6: `jobs:` is not a block mapping: 'jobs: {extra: {}}'",
        ),
        (
            _with_extra_job("  extra: &shared"),
            "not a job key this test can read: '  extra: &shared'",
        ),
        (
            _with_extra_job("  extra:# a new check"),
            "not a job key this test can read: '  extra:# a new check'",
        ),
        (
            _with_extra_job("  \"extra':"),
            "not a job key this test can read: '  \"extra\\':'",
        ),
        (
            _with_extra_job("  1extra:"),
            "not a job key this test can read: '  1extra:'",
        ),
        (
            _with_extra_job(" extra:"),
            "not a job key this test can read: ' extra:'",
        ),
        (
            _with_extra_job("  \textra:"),
            "not a job key this test can read: '  \\textra:'",
        ),
        (
            _with_extra_job("\textra:"),
            "not a job key this test can read: '\\textra:'",
        ),
        (
            _with_extra_job("  ? extra"),
            "not a job key this test can read: '  ? extra'",
        ),
        (_SAMPLE.replace("jobs:\n", "other:\n"), "0 top-level `jobs:` keys"),
        (_SAMPLE + '"jobs":\n', "2 top-level `jobs:` keys"),
    ],
    ids=[
        "flow-mapping-as-a-job",
        "flow-mapping-of-jobs",
        "flow-mapping-at-jobs",
        "anchor",
        "comment-without-space",
        "unmatched-quotes",
        "leading-digit",
        "one-space",
        "tab-after-indentation",
        "tab-as-indentation",
        "explicit-key",
        "no-jobs",
        "jobs-twice",
    ],
)
def test_the_reader_stops_at_a_line_it_cannot_read(
    workflow_text: str, message: str
) -> None:
    """Anything else at a job key's depth stops the test, not a silent pass.

    Some of these lines would not load as YAML at all, or not as a job
    GitHub accepts; the reader refuses them like the rest.
    """
    with pytest.raises(ValueError, match=re.escape(message)):
        _jobs(workflow_text)


def test_ci_gate_needs_every_other_job(workflow: str) -> None:
    """Every job of ``ci.yml`` but the gate itself is under its ``needs``.

    To add a job to the workflow, add it to that list as well.
    """
    jobs = _jobs(workflow)
    needed = _needed_by_the_gate(workflow)

    assert len(jobs) > 1
    assert len(jobs) == len(set(jobs))
    assert len(needed) == len(set(needed))
    assert sorted(needed) == sorted(set(jobs) - {"ci-gate"})


def test_ci_gate_runs_even_when_a_needed_job_failed(workflow: str) -> None:
    """Without ``always()`` a failed job would leave the gate skipped."""
    assert "    if: always()" in _gate(workflow)
