---
status: accepted — no exclusion is requested, so no ruling was needed; stricter than the plan
date: 2026-12-13
decision-makers: project owner
consulted: —
informed: —
---

# 0009 — Coverage policy

## Context and problem statement

The brief asks for 100 % line and branch coverage, enforced by the build.
A coverage figure means only as much as the list of things left out of it,
and coverage.py leaves several things out without being asked. Since
version 7.10 its built-in defaults exclude any line marked
`# pragma: no cover`, any line that holds only `...`, any branch marked
`# pragma: no branch` and any `if TYPE_CHECKING:` branch [R-COVERAGE]. A
project can add more: patterns of its own, whole files (`omit`), or a
marker that switches measurement off for a test.

The plan (section 7) and ADR 0001 proposed to keep two of those exclusions
from the start — function bodies that are a bare `...`, and
`if TYPE_CHECKING:` import blocks — and to bring them to the owner in this
record, because every exclusion is a place where untested code can hide.
This record decides what is measured, what the threshold is and what, if
anything, is left out.

## Decision drivers

* The brief: 100 % line and branch coverage, enforced in CI.
* An exclusion is a standing permission. Once a pattern is excluded, later
  code that matches it escapes the gate without anyone deciding so.
* The gate must not be switched off quietly: not by a comment in a source
  file, and not by a line of configuration that nobody reviews.
* The code is small and new. Nothing in it needs an exclusion today, so a
  rule without exceptions costs little now and is cheapest to adopt now.
* The development tools are code too: a gate that does not work protects
  nothing.

## Considered options

1. **The plan's proposal** — 100 %, with two structural exclusions: bare
   `...` bodies and `if TYPE_CHECKING:` blocks.
2. **No exclusions of any kind** — 100 %, every built-in exclusion removed,
   and the code written so that none is needed.
3. **coverage.py's defaults** — 100 %, with the comment pragmas working.
4. **A threshold below 100 %** with no exclusions.

## Decision outcome

**Option 2: no exclusions of any kind.** It asks the owner for nothing —
no exclusion is requested — and it is stricter than what the plan proposed,
which is why this record is accepted without a ruling.

### The policy

* **What is measured:** lines and branches of the shipped package,
  `src/weightstamp`, and of the development tools, `devtools`. The
  experimental module, when it exists, is inside the package and is held to
  the same gate.
* **Threshold:** `fail_under = 100`. The test run fails below it.
* **Nothing is excluded.** In `pyproject.toml`, `exclude_lines = []` and
  `partial_branches = []` replace coverage.py's built-in lists with empty
  ones [R-COVERAGE], so `# pragma: no cover`, `# pragma: no branch`, a bare
  `...` and `if TYPE_CHECKING:` are all counted like any other code. There
  is no `omit`, no `exclude_also`, no `partial_also`, and no use of the
  `no_cover` marker.
* **The code is written so that no exclusion is needed.** A method of a
  protocol or an abstract class has a body that is only a docstring, which
  is not an executable line, in place of a bare `...`. There are no
  `if TYPE_CHECKING:` blocks: a name needed only by the type checker is
  imported normally, and an import cycle that this would create is a design
  fault to be removed, not hidden.
* **Any future exclusion needs a decision record of its own and the
  owner's ruling,** naming the exact pattern or file and why the code
  cannot be written or tested otherwise.

### Two things that are not exclusions, stated so that they are not mistaken for ones

* **Constant conditions.** coverage.py has one more built-in list, for
  conditions that are constant, such as `while True:`; it is left at its
  default. In a trial on 2026-12-13 with coverage.py 7.18.0, emptying that
  list as well made coverage.py stop reporting partial branches altogether,
  which would have blinded the gate. Leaving it hides nothing: the
  interpreter compiles no branch for a constant condition, and in the same
  trial `while True:` and `if True:` added no branch to the count, so there
  was no second path to miss.
* **The replay of test commits.** The check that each `test:` commit fails
  and the next commit passes (ADR 0010) runs a few test files at a time,
  which can never reach 100 %, so that one command runs pytest with
  `--no-cov`. It judges red and green only. Coverage is judged by the full
  test run, on every pull request, and nowhere else.

### Consequences

* Good: the figure means what it says. Every line and every branch of the
  package and of the tools is executed by a test, or the build fails.
* Good: nothing to maintain and nothing to argue about: there is no list
  of excuses that could grow.
* Good: the two constructs the plan wanted to exclude turned out not to be
  needed.
* Bad: some code must be shaped for the gate. Defensive branches that
  "cannot happen" have to be reachable from a test or removed, and
  platform-specific code has to be covered on every platform the tests run
  on, since each runs the same gate.
* Bad: a docstring-only body is a less familiar idiom than `...`, and the
  ban on `if TYPE_CHECKING:` blocks gives up a common way round import
  cycles.
* Bad: 100 % coverage shows that code was executed, not that its results
  were checked. It is a floor; the tamper tests, property tests and
  known-answer tests (plan, section 7) are what test behaviour.
* Neutral: stricter than the plan. Section 7 of the plan and ADR 0001 are
  amended to match.

### Confirmation

* `tests/unit/test_coverage_policy.py` holds the two coverage tables of
  `pyproject.toml` to the exact content of this policy, so any added key —
  an `omit`, an `exclude_also`, a lower threshold — fails a test.
* The same file measures a sample that uses each of the four built-in
  exclusions and checks that every one of them is reported as not covered,
  and that the report fails below the threshold.
* The `test` job runs the whole suite with the gate on Linux, macOS and
  Windows.
* The same file holds pytest's options to `--cov` and to
  `--cov-config=pyproject.toml`, both as `pyproject.toml` writes them and as
  they are in force in the run, so an `-o addopts=...` on the command line
  fails too. It fails if any of seven files exists at the root of the
  repository. pytest would read a `pytest.toml`, `.pytest.toml`,
  `pytest.ini` or `.pytest.ini` in place of `pyproject.toml`: one of them,
  even empty, replaced every option, `--cov` among them, and the whole
  suite passed with nothing measured (found in the review of 2026-12-13).
  coverage.py reads a `.coveragerc`, `setup.cfg` or `tox.ini` when it is
  not told which file to use, and would again if `--cov-config` went.
* `tests/conftest.py` stops every run before any test is collected when
  pytest has read its settings from a file other than the repository's
  `pyproject.toml`. It looks at the file pytest read, not at whether
  coverage is measured, so the replay's runs with `--no-cov` are not
  affected. One test runs pytest with each of the four files named on
  the command line, another with each placed beside a copy of
  `pyproject.toml`, and both expect the stop; a third holds that a
  `pytest.toml` that links to `pyproject.toml` is stopped as well.
* Not checked by the build: the command in the workflow. The `test` job
  runs plain `pytest`; with nothing added to it, pytest either takes the
  options above from `pyproject.toml` or stops, save for the case in the
  next point. That nothing is added, no `--no-cov`, no `-c` and no
  `PYTEST_ADDOPTS`, is caught by review, not by the build.
* Not checked by the build either: a stray settings file that also keeps
  `tests/conftest.py` from being loaded, for example by moving pytest's
  `--confcutdir` below `tests/`, and that keeps the two tests in
  `test_coverage_policy.py` that would notice it from running, by
  narrowing `testpaths`, or with `-k` or `--deselect`. They are the test
  that lists the files which must not exist and the one that holds the
  options in force. Such a file passes every gate with coverage off:
  every other test runs and passes, and the count of tests drops by as
  few as two. Any check that pytest runs can be switched off by the same
  file. It is a new file at the root of the repository, plain to see in
  the pull request, and review is what catches it.

## Pros and cons of the options

| Option | Good | Bad |
|---|---|---|
| 1. Two structural exclusions | Familiar idioms stay available. | Two standing permissions; needs the owner's ruling; anything written as a bare `...` or under `if TYPE_CHECKING:` escapes the gate from then on. |
| 2. No exclusions (chosen) | The strictest reading of the brief; no ruling needed; nothing to maintain. | Some code must be shaped for the gate; two common idioms are given up. |
| 3. coverage.py's defaults | No configuration. | A comment in a source file switches the gate off for that code, with no decision recorded anywhere. |
| 4. A lower threshold | Easiest to meet. | Not what the brief asks for; a percentage hides which code is untested. |

## More information

* The settings and the reason for leaving the constant-condition list alone
  are recorded beside the configuration in `pyproject.toml`.
* Corrected on 2026-12-13, after a second review of the pipeline: the
  Confirmation had said that the `test` job, by running plain `pytest`,
  ran with the options in `pyproject.toml`, and named only the files
  coverage.py reads. A settings file of pytest's own at the root switched
  the gate off with every test passing. The check in `tests/conftest.py`
  and the four further file names now stop such a file; the two limits
  that remain are stated above. The policy itself is unchanged.
* Corrected again on 2026-12-13, after a third review: the second limit
  had been stated as a file that narrows the tests collected so that
  `test_coverage_policy.py` is left out. Keeping its two tests that
  would notice from running is enough, and the Confirmation now says so.
* Related: ADR 0001 (tooling and jobs), ADR 0010 (the replay of test
  commits), plan section 7 (testing).
* References: [R-COVERAGE] for the built-in exclusions and for the two
  settings that replace them; [R-PYTEST]; [R-MADR].
