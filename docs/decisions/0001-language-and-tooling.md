---
status: proposed — awaiting approval with the plan
date: 2026-12-09
decision-makers: project owner
consulted: —
informed: —
---

# 0001 — Language and tooling

## Context and problem statement

The brief fixes the language: a Python 3.12 library and command-line tool,
built test-first with strict typing, enforced layer boundaries and 100 % line
and branch coverage, as an extension of the OpenSSF model-signing library,
in a repository that is public from the first commit. This record chooses
the tools that enforce those rules, so that the rules are properties of the
build rather than of good intentions.

Tool versions were checked against the package index and vendor
documentation on 2026-12-05; the upstream library's dependencies were read
on 2026-12-09. Sources are in the "Tooling and platform" and "Upstream
projects" sections of `docs/references.md` and are cited by tag below.

## Decision drivers

* Every quality rule that a tool can check must fail the build automatically,
  and GitHub must enforce the result.
* Hard rule 2: the upstream library is a runtime dependency. Beyond it and
  the cryptographic library, nothing is added that the standard library can
  do — each dependency is licence surface (ADR 0004) and attack surface.
* Reproducible: one lockfile, exact versions, hashes.
* Maintained tools with stable releases; no gates on preview features.
* Everything pushed is public at once, so mistakes must be caught before the
  push where possible.

## Considered options

| Concern | Options considered | Chosen |
|---|---|---|
| Language level | 3.12 only · 3.12 and later | **`requires-python = ">=3.12"`**; 3.12 is the tested floor, the current stable release is tested too [R-PYTHON-VERSIONS] |
| Runtime dependencies | fixed by hard rules 1 and 2 | **`model-signing`** (the upstream library, pinned as ADR 0006 records) [R-MT] and **`cryptography`** (ADR 0002); an optional `gcp` extra for Google's client libraries |
| Project and lockfile manager | uv · Poetry · pip-tools · Hatch | **uv** (0.13.x) with a committed `uv.lock`; CI uses `uv sync --locked` [R-UV] |
| Build backend | `uv_build` · hatchling · setuptools | **`uv_build`** — pure Python, no build-time dependencies [R-UV] |
| Lint and format | Ruff · Flake8 + Black + isort | **Ruff** (0.17.x, pinned exactly) [R-RUFF] |
| Type checker | mypy · Pyright · ty | **mypy** (2.4.x) with `strict = true` and `warn_unreachable = true` [R-MYPY] |
| Layer enforcement | import-linter · hand-written checks | **import-linter** (2.17) [R-IMPORT-LINTER] |
| Test runner | pytest · unittest | **pytest** (9.x) [R-PYTEST] |
| Coverage | coverage.py via pytest-cov | **coverage.py** (7.18) — `branch = true`, `fail_under = 100` [R-COVERAGE] |
| Property-based tests | Hypothesis | **Hypothesis** (6.170.x) — *a named licence exception, ADR 0004* [R-HYPOTHESIS] |
| Command-line framework | `argparse` (standard library) · Click · Typer | **`argparse`** — reconsidered below |
| Commit convention check | conventional-pre-commit · commitlint · gitlint | **conventional-pre-commit** (4.5), locally and in CI [R-CONVCOMMITS] |
| Git hooks | prek · pre-commit | **prek** reading a standard `.pre-commit-config.yaml` |
| Bill of materials | cyclonedx-bom · uv's export (preview) | **cyclonedx-bom** (9.x), CycloneDX 1.7, from the locked environment [R-CYCLONEDX-PY], [R-CYCLONEDX] — *blocked on licences, see below* |
| Dependency vulnerabilities | dependency review · pip-audit · `uv audit` (preview) | **GitHub dependency review** on pull requests [R-GH-DEPREVIEW], **pip-audit** on the lockfile — *blocked on licences, see below* — and Dependabot alerts |
| Static security analysis | CodeQL · Bandit · Ruff `S` rules | **CodeQL** [R-GH-CODESCAN] **and Ruff `S` rules**; Bandit dropped |
| Secret scanning | GitHub secret scanning · gitleaks | **both**: GitHub's secret scanning with push protection [R-GH-SECRETS], and gitleaks as a hook and a job |
| Workflow linting | zizmor | **zizmor** |
| Licence headers and sign-off | scripts of our own · third-party apps | **two small scripts in `tools/`**, run as hooks and jobs (ADR 0004, ADR 0010) |
| Decision records | MADR 4.0.0 | **MADR 4.0.0** in `docs/decisions/` [R-MADR] |
| Diagrams | Mermaid | **Mermaid** in Markdown |
| Documentation site | Zensical · Sphinx · MkDocs Material | **deferred** to ADR 0013, with the Outreach drafts |

## Decision outcome

Adopt the "Chosen" column. Points that need saying beyond the table:

* **Two direct runtime dependencies, and what the upstream one brings.**
  The base install declares `model-signing` and `cryptography`. Release
  1.1.1 of the upstream library imports two packages it does not declare,
  `certifi` and pyOpenSSL, which is one reason for the pin (ADR 0006).
  Resolved with those two for Python 3.12 on 2026-12-09, the install comes
  to 34 distributions: Sigstore's Python client, the Sigstore and in-toto
  data models, Pydantic, the TUF client, Rich, Click and a network stack
  among them.
* **`argparse` stays, although Click now arrives anyway.** Upstream's
  command line uses Click, so Click (BSD-3-Clause) is in every install.
  That removes the cost of installing it, not the cost of depending on it:
  importing it would make it a third declared dependency to track, and its
  presence is an accident of upstream's packaging that would end if
  upstream moved its command line into an optional extra. Three commands
  and a small `keygen` do not need more than the standard library, and no
  command is offered upstream, so matching upstream's framework gains
  nothing there. Click remains the fallback. Whichever framework is used,
  the notice required by hard rule 5 is printed at the top of `--help` for
  the tool and for every command, and a test asserts the exact text.
* **Bandit goes; gitleaks stays.** Ruff's `S` rules are the same rule
  family as Bandit [R-RUFF], and CodeQL is now available as the analysis
  the brief asks for, so Bandit would only repeat Ruff. GitHub's secret
  scanning runs automatically on a public repository [R-GH-SECRETS], but
  what it finds after a push is already public. gitleaks runs before the
  commit as a hook, and as the `secrets` job it gives the single required
  check something to depend on. It is a stand-alone binary (MIT), not a
  Python dependency.
* **Ruff follows upstream's settings where upstream has one** — 80 columns,
  Google-style docstrings, one import per line, no relative imports [R-MT]
  — so that a piece offered upstream needs no reformatting.
* **Coverage cannot be quietly excluded.** `exclude_lines` is reduced to two
  structural patterns (function bodies that are a bare `...`, and
  `if TYPE_CHECKING:` blocks) and `partial_branches` is empty, so
  `# pragma: no cover` and `# pragma: no branch` have no effect
  [R-COVERAGE]. A CI check also fails on `omit`, `exclude_also`, the
  `no_cover` marker and `--no-cov`. The two structural patterns are
  themselves exclusions and are put to the owner for approval in ADR 0009;
  any further exclusion needs a decision record of its own.
* **Import rules are four contracts** [R-IMPORT-LINTER]: (1) layers —
  `adapters` above `application` above `domain` — inside every bounded
  context; (2) independence between bounded contexts; (3) the command line
  and composition root above everything; (4) import bans:
  `weightstamp.upstream` is the only importer of `model_signing`;
  `weightstamp.crypto` is the only importer of `cryptography`; `google.*`
  only in the Cloud KMS provider adapter; `hashlib`, network and file
  modules in no `domain` or `application` package nor the shared kernel;
  and, once it exists, `weightstamp.experimental` imported only by the
  composition root. A sample configuration with the first three contracts
  and the `cryptography`, `google` and `hashlib` bans was tried on
  2026-12-05 and behaved as intended; the other bans are still to be
  written and tested.
* **Two chosen tools are blocked on licences.** `cyclonedx-bom` brings
  `chardet` (0BSD), `fqdn` (MPL-2.0), `isoduration` (ISC) and `defusedxml`
  (PSF-2.0); `pip-audit` brings `defusedxml` too. None is within the
  licence rule or a named exception (ADR 0004). Before the lockfile is
  built each tool is replaced by something that needs no exception, or its
  dependencies are brought to the owner by name.
* **Preview features are not gates.** `uv audit`, `uv format`, `uv check` and
  uv's bill-of-materials export are preview features today [R-UV], so the
  stand-alone tools are used instead.
* **Dependency updates:** Dependabot for `uv`, `github-actions` and
  `pre-commit`, with a seven-day cooldown, mirrored by uv's `exclude-newer`.
  Security updates and the cryptographic library are exempt from the
  cooldown: its maintainers support only the latest release (ADR 0002). The
  upstream library moves only by a reviewed change of its pin, gated by the
  compatibility tests. Dependabot documents uv support at an older uv
  version [R-GH-DEPENDABOT], so the first update is treated as a trial;
  Renovate is the fallback.
* **Actions are pinned to full commit hashes** with the version in a comment;
  default workflow permissions are read-only [R-GH-ACTIONS-SEC].
* **`main` is protected** by a ruleset: changes arrive by pull request, the
  `ci-gate` check is required, and the owner merges [R-GH-BRANCHES],
  [R-GH-RULESETS]. Standard runners are free for public repositories
  [R-GH-BILLING], so tests run on Linux, macOS and Windows on every pull
  request.

### Continuous-integration jobs

On every pull request: `lint` · `typecheck` · `architecture` (import-linter)
· `test` (coverage gate) · `compat` (the upstream compatibility tests:
upstream's own test cases and the specification's test suite against our
adapter [R-OMS-CONFORMANCE], and signature files exchanged with the stock
upstream tool) · `licences` and `notices` (ADR 0004) · `licence-headers` ·
`sign-off` (a commit by a person must carry that person's `Signed-off-by`;
a commit made in the assistant's session must carry `Assisted-by:` and no
`Signed-off-by`, and is covered by the owner's sign-off on the merge; ADR
0010 fixes the rule, including how the two kinds of commit are told apart
and how Dependabot's commits are treated) · `audit` (lock check,
pip-audit) · `codeql` · `dependency-review` · `secrets` (gitleaks) ·
`workflows` (zizmor) · `commits` (conventional commits; fails if a `feat:`
or `fix:` commit is not preceded by a failing `test:` commit) · `wording`
(fails on "certified", "certification", "compliant", "compliance",
"validated", "validation", "audited", "audit" or "quantum-proof" outside an
allow-list that holds the rule-5 notice, the Apache header, the disclaimers
and technical uses such as "schema validation" and "vulnerability audit") ·
`build` (wheel, source distribution, bills of materials) · `docs` (until ADR
0013 chooses a site tool: relative links and reference tags resolve;
afterwards the site builds as well) · `ci-gate` (depends on every job above;
the single required check).

On every push to `main`: `merge-sign-off` (fails if the merge commit lacks
the owner's `Signed-off-by`; a check after the fact, which cannot stop the
merge).

Scheduled or on demand: `property-nightly` (randomised Hypothesis run) ·
`algorithm-status` (monthly; opens a review issue) · `upstream-drift`
(re-fetches Sigstore's draft of bundle version 2 and the upstream library
and opens an issue on any change) · `live-kms` (opt-in, real cloud keys) ·
`release` (signs with the tool itself, ADR 0011; fails if the algorithm
status review is more than 31 days old).

### Consequences

* Good: every quality rule a tool can check — lint, typing, layer
  boundaries, coverage, licences, licence headers, sign-off, commit order
  and format, wording — is a failing job, and GitHub enforces the single
  required check. Rules a tool cannot fully check (no home-made primitives;
  decision record before code) rest on the owner's review.
* Good: a public repository gives CodeQL, dependency review, secret
  scanning, Pages and artefact attestations on the free plan [R-GH-PAGES],
  [R-GH-ATTEST]; no substitutes are needed.
* Bad: the runtime dependency set is no longer small. Extending upstream
  means installing 34 distributions where the cryptographic library alone
  needs three, including network-capable code that the offline signing
  paths do not need, and six of them are admitted only as named licence
  exceptions.
* Bad: two chosen tools cannot enter the lockfile until the licence question
  above is settled; the bills of materials and the vulnerability audit wait
  on it.
* Bad: `argparse` gives plainer help text and needs a little more test code
  than Click.
* Neutral: Python 3.12 receives security fixes only, until October 2028
  [R-PYTHON-VERSIONS]. It remains the floor because the brief names it.

### Confirmation

* A canary test proves each gate bites: a wrong import (including
  `model_signing` outside `weightstamp.upstream`), an untyped function, an
  uncovered branch, a disallowed licence, a missing licence header, a
  commit that breaks the sign-off rule (a person's commit without
  `Signed-off-by`, or an assistant's commit that carries one), a merge
  commit without the owner's sign-off, a forbidden word and a
  non-conventional commit message each fail their job in a test fixture.
* `uv lock --check` passes in CI; the lockfile is the only source of versions.
* The first pull request lists the repository settings that only the owner
  can apply, the ruleset and push protection among them.

## Pros and cons of the options

| Concern | Chosen, and why | Not chosen, and why |
|---|---|---|
| Command-line framework | **`argparse`.** No declared dependency; adequate for three commands and `keygen`. Cost: plainer help and a little more test code. | **Click.** Already installed through upstream; stable, better help text and test helpers; but a third declared runtime dependency, present only for as long as upstream keeps it in its base install. **Typer.** Requires Pydantic and Rich, bundles its own copy of Click, is still classified beta, changed architecture twice in 2026 [R-TYPER], and brings `shellingham` (ISC), outside the licence rule. |
| Static analysis | **CodeQL and Ruff `S`.** CodeQL is what the brief asks for; Ruff `S` runs locally in the same pinned tool as the linter. | **Bandit.** The same rule family as Ruff `S`: one more tool and its dependencies to clear, for no extra coverage. |
| Secret scanning | **GitHub's secret scanning and gitleaks.** One acts on the server, the other before the commit. | **GitHub's alone.** Nothing to maintain, but it is a repository setting rather than a job, and what it finds after a push is already public. |
| Build backend | **`uv_build`.** No build-time dependencies. Cost: its upper bound is bumped with each uv minor release. | **hatchling.** Flexible, and what upstream uses, but pulls in `pathspec` (MPL-2.0) and other packages at build time. **setuptools.** More configuration and build-time code than a pure-Python package needs. |
| Project manager | **uv.** One tool for environments, a cross-platform lockfile and builds. | **Poetry, Hatch.** Each adds its own lockfile or environment model with no advantage here. **pip-tools.** Lockfiles are per platform. |
| Type checker | **mypy.** The brief names it; `strict` is a single documented switch [R-MYPY]. | **ty.** Reached 1.0 on 2026-12-01 and has no single strict switch [R-TY]; it may run as an advisory job. **Pyright.** Good, but adds a Node toolchain. |
| Lint and format | **Ruff.** One pinned tool for linting, formatting, import order and the security rules; also what upstream uses. | **Flake8 + Black + isort.** Three tools and several plug-ins to pin and keep in agreement. |
| Tests, commits, hooks | **pytest**, **conventional-pre-commit**, **prek** (a single binary reading the standard hook configuration, so pre-commit remains a drop-in fallback). | **unittest** lacks the fixtures and the Hypothesis and coverage plug-ins the brief relies on. **commitlint** needs Node; **gitlint** has had no stable release since 2023. |

## More information

* Tool licences are checked under ADR 0004 before each is added. Under the
  owner's ruling of 2026-12-09, `hypothesis` and `pathspec` (which mypy
  requires) are MPL-2.0 and admitted by name; the wider list of 2026-12-06
  is withdrawn, so any other tool dependency outside the four licences stops
  the build and goes back to the owner.
* Related: ADR 0002 (cryptographic library), 0004 (licences), 0006
  (relationship to the upstream format, including the pin), 0009 (coverage
  policy), 0010 (contribution policy), 0011 (release signing), 0013
  (documentation site).
