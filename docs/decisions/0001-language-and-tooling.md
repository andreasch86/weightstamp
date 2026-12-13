---
status: accepted (plan approved by the owner on 2026-12-13); amended the same day to match the pipeline as built
date: 2026-12-13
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

The record was amended on 2026-12-13, when the pipeline was built: the
coverage policy has no exclusions (ADR 0009), the checks of our own live in
a tested `devtools` package, the two tools that were blocked on licences
are admitted, and the list of jobs says which exist and which wait for a
later decision record. It was amended again the same day, after the review
of the pipeline: uv is pinned by checksum as well as by version, and the
record says what uv's own cooldown does to a security fix and what is
known about Dependabot's uv. After a second review, the same day, the Go
release that builds gitleaks is pinned by checksum and version too.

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
| Coverage | coverage.py via pytest-cov | **coverage.py** (7.18) — `branch = true`, `fail_under = 100`, no exclusions (ADR 0009) [R-COVERAGE] |
| Property-based tests | Hypothesis | **Hypothesis** (6.170.x) — *a named licence exception, ADR 0004* [R-HYPOTHESIS] |
| Command-line framework | `argparse` (standard library) · Click · Typer | **`argparse`** — reconsidered below |
| Commit convention check | a check of our own · conventional-pre-commit · commitlint · gitlint | **a check of our own** in CI (`devtools.commits`), which also checks commit order and the sign-off rule (ADR 0010); **conventional-pre-commit** (4.5) as the local hook [R-CONVCOMMITS] |
| Git hooks | prek · pre-commit | **prek** reading a standard `.pre-commit-config.yaml` |
| Bill of materials | cyclonedx-bom · uv's export (preview) | **cyclonedx-bom** (9.x), CycloneDX 1.7, from the locked environment [R-CYCLONEDX-PY], [R-CYCLONEDX] — *admitted on 2026-12-13, see below* |
| Dependency vulnerabilities | dependency review · pip-audit · `uv audit` (preview) | **GitHub dependency review** on pull requests [R-GH-DEPREVIEW], **pip-audit** on the locked environment — *admitted on 2026-12-13, see below* — and Dependabot alerts |
| Static security analysis | CodeQL · Bandit · Ruff `S` rules | **CodeQL** [R-GH-CODESCAN] **and Ruff `S` rules**; Bandit dropped |
| Secret scanning | GitHub secret scanning · gitleaks | **both**: GitHub's secret scanning with push protection [R-GH-SECRETS], and gitleaks as a job; as a hook too once a download of its binary can be verified |
| Workflow linting | zizmor | **zizmor** (1.33.x) [R-ZIZMOR] |
| Licence headers, sign-off, wording, documents, licence gate | code of our own · third-party apps | **modules of a `devtools` package**, standard library only, typed, tested and held to the same coverage gate as the package, run as jobs; never shipped in the wheel (ADR 0004, ADR 0009, ADR 0010) |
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
  what it finds after a push is already public. gitleaks was to run before
  the commit as a hook, and as the `secrets` job it gives the single
  required check something to depend on. It is a stand-alone binary (MIT),
  not a Python dependency. No download of that binary could be verified
  when the pipeline was built, so the `secrets` job builds it from source
  at the commit its release tag names [R-GITLEAKS], and there is no
  gitleaks hook yet: until there is, what stands between a secret and a
  public push is GitHub's push protection alone, and the job finds the rest
  before a merge, not before a push. The Go release that builds it is
  held to the same rule. The job downloads it from go.dev and checks the
  archive against a SHA-256 written in the workflow before anything in it
  runs; the value is the one go.dev publishes for that archive, and the
  archive fetched when the pin was set hashed to the same [R-GO-RELEASES].
  `actions/setup-go`, read at v7.1.0, is not used: it checks no checksum
  of the archive it downloads. The release chosen, 1.27.5, was the newest
  on 2026-12-13; Go supports each major release until two newer ones
  exist, and gitleaks asks for 1.24.11 or later. The build runs with
  `GOTOOLCHAIN=local`, so the go command fetches no other toolchain.
  Dependabot sees none of these pins: the gitleaks commit, the Go version
  and its checksum are moved by hand, the version and checksum together.
* **Ruff follows upstream's settings where upstream has one** — 80 columns,
  Google-style docstrings, one import per line, no relative imports [R-MT]
  — so that a piece offered upstream needs no reformatting.
* **Coverage cannot be quietly excluded.** `exclude_lines` and
  `partial_branches` are both empty, so `# pragma: no cover`,
  `# pragma: no branch`, a bare `...` and an `if TYPE_CHECKING:` block are
  all counted [R-COVERAGE]. There is no `omit` and no `exclude_also`, and
  a test holds the coverage settings to exactly that content. The gate
  covers the package and the `devtools` package alike. The two structural
  exclusions first proposed here were not taken: the code is written so
  that neither is needed. Any exclusion needs a decision record of its own
  and the owner's ruling (ADR 0009).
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
  written and tested. A contract is added when the code it governs exists.
  In force today, with only the command line and the notice in the package:
  the command line is the top layer and nothing below imports it (the
  present form of contract 3); nothing in `weightstamp` imports `devtools`;
  and nothing in `weightstamp` imports `cryptography`, `model_signing`,
  `google` or `hashlib` at all (contract 4, before any package is allowed
  to). Contract 1 arrives with the first bounded context and contract 2
  with the second; each ban of contract 4 narrows to "outside the one
  package allowed to" when that package is added.
* **Two chosen tools needed licence exceptions.** `cyclonedx-bom` brings
  `chardet` (0BSD), `fqdn` (MPL-2.0), `isoduration` (ISC) and `defusedxml`
  (PSF-2.0); `pip-audit` brings `defusedxml` too. None is within the
  licence rule. They were brought to the owner by name, and on 2026-12-13
  the owner admitted all four, for development only and never distributed
  (ADR 0004). Both tools are in the lockfile.
* **Preview features are not gates.** `uv audit`, `uv format`, `uv check` and
  uv's bill-of-materials export are preview features today [R-UV], so the
  stand-alone tools are used instead.
* **Dependency updates:** Dependabot for `uv`, `github-actions` and
  `pre-commit`, with a seven-day cooldown, mirrored by uv's `exclude-newer`.
  Security updates and the cryptographic library are exempt from the
  cooldown: its maintainers support only the latest release (ADR 0002). The
  upstream library moves only by a reviewed change of its pin, gated by the
  compatibility tests. Neither is a dependency yet; each exemption is
  written into the configuration when its library is added. Dependabot's
  cooldown never delays a security update [R-GH-DEPENDABOT-OPTIONS]. uv's
  `exclude-newer` does: it locks no release younger than seven days, for
  Dependabot or for a person, while `pip-audit` fails as soon as an
  advisory is published. The way to take a fix inside the window is uv's
  own per-package override, `exclude-newer-package`, added for that
  package and removed when the release is seven days old;
  `CONTRIBUTING.md` gives the steps.
  Dependabot documents uv support at an older uv version
  [R-GH-DEPENDABOT], so the first update is treated as a trial; Renovate is
  the fallback. Read on 2026-12-13, Dependabot's own source pins uv 0.13.7,
  which is outside the range `pyproject.toml` requires, so its uv updates
  are expected to fail until its uv catches up; that was read, not seen in
  a run, and what to do about it is put to the owner.
* **Actions are pinned to full commit hashes** with the version in a comment;
  default workflow permissions are read-only [R-GH-ACTIONS-SEC]. Each hash
  was checked against its release tag with `git ls-remote`, and each
  action's inputs were read at that commit [R-ACTIONS-PINNED]. uv itself
  is pinned by version and by the SHA-256 of its release archive for each
  kind of runner, written in the workflows; the action that installs it
  accepts no archive without a checksum. The Go release that builds
  gitleaks is pinned the same way, by version and by the SHA-256 of its
  archive, which `sha256sum --check` compares before the archive is
  unpacked.
* **`main` is protected** by a ruleset: changes arrive by pull request, the
  `ci-gate` check is required, and the owner merges [R-GH-BRANCHES],
  [R-GH-RULESETS]. Standard runners are free for public repositories
  [R-GH-BILLING], so tests run on Linux, macOS and Windows on every pull
  request; the workflows name each runner image explicitly [R-GH-RUNNERS].
* **`ci-gate` always runs.** GitHub counts a job skipped by its own
  condition as a success, and a job that depends on a failed job is
  skipped [R-GH-REQUIRED-CHECKS]. A required check that could be skipped
  would therefore pass when something before it had failed. `ci-gate` runs
  whatever happened to the jobs it depends on and fails unless every one
  of them succeeded; the only skips it accepts are those of the two jobs
  that run on pull requests only, and only on a push.

### Continuous-integration jobs

**Built** (2026-12-13). Workflow `ci.yml`, on every pull request and every
push to `main`: `lint` (Ruff: lint and format) · `typing` (mypy, strict) ·
`architecture` (import-linter) · `test` (the whole suite with the coverage
gate, on Linux, macOS and Windows with Python 3.12, and on Linux with the
newest Python the locked tools support) · `licences` (writes the software
bill of materials, checks every licence against the policy, checks that
no locked package is left unjudged because it is installed on another
platform only, and checks that the generated notices are current;
ADR 0004) · `headers` (licence headers)
· `wording` (fails on "certified", "compliant", "compliance", "validated",
"audited", "quantum-proof", "future-proof", "unbreakable" or
"military-grade" unless the sentence is listed, word for word, in an
allow-list that holds the rule-5 notice, the Apache header and the
disclaimers) · `documents` (relative links and reference tags resolve,
tables are regular, code fences are closed) · `commits` (pull requests
only: conventional subjects; a `feat:` or `fix:` commit on code directly
after a `test:` commit; the sign-off rule, under which a commit by a person
must carry that person's `Signed-off-by`, a commit made in the assistant's
session must carry `Assisted-by:` and no `Signed-off-by`, and Dependabot's
commits are exempt; and a replay that shows each `test:` commit failing and
the next commit passing; ADR 0010) · `audit` (lock check, pip-audit) ·
`workflows` (zizmor, its offline audits) · `secrets` (gitleaks over the
branch's history) ·
`dependency-review` (pull requests only) · `build` (wheel and source
distribution; the wheel holds the package and nothing else) · `ci-gate`
(depends on every job above and fails unless each one succeeded, or was
skipped because it runs on pull requests only; the single required check).

Workflow `codeql.yml`, on pull requests, on pushes to `main` and weekly:
CodeQL for the Python code and for the workflows themselves. It reports
through code scanning, not through `ci-gate`. In a public repository,
GitHub disables a workflow that has a schedule after 60 days without
activity, and a disabled workflow is not triggered
[R-GH-DISABLE-WORKFLOWS]; whether this one's runs on pull requests and
pushes stop as well is not documented, so if code-scanning results stop
appearing on pull requests, the workflow's page is the first place to
look.

Workflow `main-signoff.yml`, on every push to `main`: `merge-sign-off`
(fails if the pushed commit lacks a person's `Signed-off-by`; a check after
the fact, which cannot stop the merge).

Workflow `scheduled.yml`: `property-nightly` (the tests with Hypothesis's
randomised profile, every night) · `algorithm-status` (monthly; opens a
review issue unless one is already open).

**Waiting for a later decision record.** None of these exists yet, and
none is present as an empty job; `ci-gate` gains each one when it is added.

| Job | What it will do | Waits for |
|---|---|---|
| `compat` | the upstream compatibility tests: upstream's own test cases and the specification's test suite against our adapter [R-OMS-CONFORMANCE], and signature files exchanged with the stock upstream tool | ADR 0006, which records the pin |
| `upstream-drift` | re-fetches Sigstore's draft of bundle version 2 and the upstream library, and opens an issue on any change | ADR 0006 |
| `live-kms` | opt-in tests against real cloud keys | ADR 0007 and the "Cloud keys" milestone |
| `release` | signs with the tool itself; fails if the algorithm status review is more than 31 days old | ADR 0011 |
| the site build, inside `documents` | builds the documentation site | ADR 0013 |
| the cryptographic bill of materials, inside `build` | lists the algorithms and keys in use | the "Evidence pack" milestone |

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
* Bad: the tools that write the bill of materials and run the
  vulnerability audit brought four packages outside the licence rule, which
  had to be admitted by name (ADR 0004).
* Bad: the checks of our own are code, to be maintained and tested like the
  package.
* Bad: `argparse` gives plainer help text and needs a little more test code
  than Click.
* Neutral: Python 3.12 receives security fixes only, until October 2028
  [R-PYTHON-VERSIONS]. It remains the floor because the brief names it.

### Confirmation

* A canary test proves that a gate bites. Written, each failing its gate
  in a test fixture: an uncovered line or branch behind each of
  coverage.py's built-in exclusions, a disallowed licence, a package with
  no licence in its metadata, a stale notices file, a missing licence
  header, a commit that breaks the sign-off rule (a person's commit without
  `Signed-off-by`, or an assistant's commit that carries one), a merge
  commit without a person's sign-off, a forbidden word, a non-conventional
  commit message, a `feat:` commit with no failing test before it, and a
  broken link or an undefined reference tag.
* Still to be written: canaries for the import contracts (a wrong import,
  including `model_signing` outside `weightstamp.upstream`) and for strict
  typing (an untyped function). Until they exist, nothing in the
  repository shows that those two gates fail when they should.
* `uv lock --check` passes in CI; the lockfile is the only source of versions.
* The first pull request lists the repository settings that only the owner
  can apply, the ruleset and push protection among them.

## Pros and cons of the options

| Concern | Chosen, and why | Not chosen, and why |
|---|---|---|
| Command-line framework | **`argparse`.** No declared dependency; adequate for three commands and `keygen`. Cost: plainer help and a little more test code. | **Click.** Already installed through upstream; stable, better help text and test helpers; but a third declared runtime dependency, present only for as long as upstream keeps it in its base install. **Typer.** Requires Pydantic and Rich, bundles its own copy of Click, is still classified beta, changed architecture twice in 2026 [R-TYPER], and brings `shellingham` (ISC), outside the licence rule. |
| Static analysis | **CodeQL and Ruff `S`.** CodeQL is what the brief asks for; Ruff `S` runs locally in the same pinned tool as the linter. | **Bandit.** The same rule family as Ruff `S`: one more tool and its dependencies to clear, for no extra coverage. |
| Secret scanning | **GitHub's secret scanning and gitleaks.** One acts on the server when something is pushed, the other on every pull request and, once it is a hook, before the commit. | **GitHub's alone.** Nothing to maintain, but it is a repository setting rather than a job, and what it finds after a push is already public. |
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
  the build and goes back to the owner. On 2026-12-13 the owner admitted
  `fqdn`, `isoduration`, `chardet` and `defusedxml` by name, for the
  bill-of-materials tool and the vulnerability auditor.
* Related: ADR 0002 (cryptographic library), 0004 (licences), 0006
  (relationship to the upstream format, including the pin), 0009 (coverage
  policy), 0010 (contribution policy), 0011 (release signing), 0013
  (documentation site).
