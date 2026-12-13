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
line. That works because the file is written plainly: job names at two
spaces under ``jobs:``, and the needed jobs as a block list. The reader
below is tested on a sample first; it finds nothing, and the tests fail, if
the file stops being written that way.
"""

import pathlib
import re

import pytest


_JOB = re.compile(r"  ([A-Za-z0-9_-]+):")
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


def _jobs(workflow: str) -> list[str]:
    """Returns the names of a workflow's jobs, in file order."""
    lines = workflow.splitlines()
    below = lines[lines.index("jobs:") + 1 :]
    return [found.group(1) for found in map(_JOB.fullmatch, below) if found]


def _needed_by_the_gate(workflow: str) -> list[str]:
    """Returns the jobs that ``ci-gate`` lists under ``needs``."""
    lines = workflow.splitlines()
    start = lines.index("    needs:", lines.index("  ci-gate:")) + 1
    needed = []
    for line in lines[start:]:
        found = _NEEDED.fullmatch(line)
        if found is None:
            break
        needed.append(found.group(1))
    return needed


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
    lines = workflow.splitlines()
    gate = lines[lines.index("  ci-gate:") :]

    assert "    if: always()" in gate
