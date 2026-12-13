---
status: accepted (owner's rulings of 2026-12-09 and 2026-12-13); wording approved with the plan on 2026-12-13; rules 2, 4 and 5 amended the same day after the pipeline review, put to the owner with pull request 60 (see More information)
date: 2026-12-13
decision-makers: project owner
consulted: —
informed: —
---

# 0004 — Licensing and attribution

## Context and problem statement

The project signs other people's models, so its own supply chain has to be
in order. The brief of 2026-12-09 fixes the project's own terms — Apache
2.0, public from the first commit — and the owner has named the copyright
holder. It also sets the rule for everything the project takes in: check a
dependency's licence before adding it; permissive licences only (MIT, BSD,
Apache 2.0); stop and ask about anything else; fail the build on a
disallowed licence; generate the notices; credit upstream prominently;
never copy code or text without recording its source and licence; use no
name or logo in a way that implies endorsement.

Two licence checks show that the rule cannot be met by those licences
alone: one of the likely tooling and cloud packages (78 distributions,
resolved for Python 3.12 on 2026-12-05) and one of the runtime tree of the
upstream library [R-MT] (34 distributions, resolved on 2026-12-09). The
packages outside the rule were put to the owner rather than quietly
accepted. This record states the owner's ruling of 2026-12-09, the ruling
of 2026-12-13 that admitted four more packages by name, how the rule is
enforced, and what is still to be settled.

## Decision drivers

* The owner's rule: permissive licences only; stop and ask about anything
  else.
* The build must fail automatically on a disallowed licence.
* Attribution must be generated, not hand-maintained, so it cannot drift.
* Upstream is credited prominently, and nothing implies its endorsement.
* Pieces offered upstream must fit upstream's own licence, Apache-2.0
  [R-MT].

## Considered options

1. **The four licences only** — MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0,
   with no exceptions.
2. **The four licences plus exceptions by package name** — each exception
   names one package, its licence, its scope and the owner's approval.
3. **A wider list of permissive licences plus named exceptions** — the four,
   plus ISC, PSF-2.0, MIT-0 and 0BSD as licences. Approved on 2026-12-06;
   withdrawn on 2026-12-09.
4. **Category rule** — "any OSI-approved permissive licence".

## Decision outcome

**Option 2**, by the owner's ruling of 2026-12-09. The ruling of
2026-12-13 added four exceptions under the same option; it did not widen
the rule.

### The project's own licence

Apache License 2.0 [R-APACHE2]; copyright holder **The weightstamp
Authors**. The repository carries `LICENSE` (the full text) and `NOTICE`
(the copyright line, the credit to upstream, and a record of any copied
material). Every source file — Python, scripts, workflows and configuration
where the format allows a comment — starts with this header, with the year
the file was created:

```text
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
```

It is the standard Apache header, the same form the upstream library uses.
A CI job fails on a missing or altered header in any Python or shell file
(ADR 0001); in workflows and configuration files the header is kept by
review. Its phrase "in compliance with the License" is the licence's own
wording, not a claim about this project.

### Dependencies

**The rule**, for every dependency, direct or transitive: `MIT`,
`BSD-2-Clause`, `BSD-3-Clause` or `Apache-2.0`.

**Named exceptions.** Each covers one package only; another package under
the same licence is not covered.

| Package | Licence | Scope | Why it is needed | Ruling |
|---|---|---|---|---|
| `cffi` | MIT-0 | runtime | required by `cryptography` (ADR 0002) | 2026-12-09 |
| `typing_extensions` | PSF-2.0 | runtime | required by the upstream library and by packages in its tree | 2026-12-09 |
| `certifi` | MPL-2.0 | runtime | imported by the upstream library's certificate method; a data file of CA certificates, used unmodified | 2026-12-09 |
| `dnspython` | ISC | runtime | arrives through the upstream library: Sigstore's Python client → `sigstore-rekor-types` → `pydantic[email]` → `email-validator` | 2026-12-09 |
| `email-validator` | Unlicense | runtime | the same chain | 2026-12-09 |
| `sigstore-models` | MIT licence file; licence metadata blank | runtime | required by the upstream library and by Sigstore's Python client | 2026-12-09 |
| `hypothesis` | MPL-2.0 | test only, never distributed | property-based tests are required by the brief | 2026-12-09 |
| `pathspec` | MPL-2.0 | development only | required by `mypy` | 2026-12-09 |
| `fqdn` | MPL-2.0 | development only, never distributed | required by the bill-of-materials tool, `cyclonedx-bom`, through the schema checking of its library (`jsonschema`) | 2026-12-13 |
| `isoduration` | ISC | development only, never distributed | the same chain | 2026-12-13 |
| `chardet` | 0BSD | development only, never distributed | required by `cyclonedx-bom` | 2026-12-13 |
| `defusedxml` | PSF-2.0 | development only, never distributed | required by `cyclonedx-bom` and by the vulnerability auditor, `pip-audit`, through a shared library (`py-serializable`) | 2026-12-13 |

The exceptions number twelve. The four of 2026-12-13 are what the two
tools that were blocked needed (ADR 0001): with them `cyclonedx-bom` and
`pip-audit` entered the lockfile, and with those the bill of materials,
the licence gate, the generated notices and the vulnerability audit exist.
None of the four is installed with the package or shipped in it.

The wider list approved on 2026-12-06 — ISC, PSF-2.0, MIT-0 and 0BSD as
licences, and `fqdn` by name — stays withdrawn: `fqdn` is now admitted
again, but by its own ruling. Anything else stops the build
and goes back to the owner. MPL-2.0 is file-level copyleft: using an
unmodified MPL library places no condition on our own source files
[R-MPL2], but it is not one of the four licences, so it is admitted only by
name.

**What the first lockfile showed** (built on 2026-12-13, development tools
only):

* Eight of the twelve are installed today: `typing_extensions` (through
  `mypy`), `certifi` (through `pip-audit`), `hypothesis`, `pathspec` and
  the four of 2026-12-13. The other four — `cffi`, `dnspython`,
  `email-validator` and `sigstore-models` — arrive with the cryptographic
  library and the upstream library. The gate reports an exception whose
  package is not installed; it does not fail on it.
* `defusedxml` declares its licence only as "PSFL". The bill-of-materials
  tool reports that as the identifier `Python-2.0`, while the licence file
  in the package is the Python Software Foundation licence, version 2,
  which is what the owner's ruling names. The gate compares an exception
  with what the bill of materials says, so the exceptions file records the
  reported identifier and says why. This is put to the owner with the pull
  request that builds the pipeline.

**Found, not admitted.** This needs the owner's ruling by name, or a
replacement that needs none, before it is added:

| Package | Licence | Wanted by |
|---|---|---|
| `mldsa` | CC0-1.0 OR 0BSD | the test-only independent verifier (ADR 0002) |

### Rules

1. *Check before adding.* A pull request that adds or upgrades a dependency
   states the licence of the package and of everything it pulls in.
2. *Fail the build.* CI generates the CycloneDX software bill of materials
   [R-CYCLONEDX] from the locked environment and checks every component
   against the rule and the exceptions file. An unknown, missing or
   disallowed licence fails the build. The bill of materials describes the
   one platform it is written on, so the gate also reads the lockfile: a
   locked package that is not a component, because it is installed on
   another platform only, fails the build unless a manual determination
   (rule 4) records its licence for the locked version, and that licence
   is then held to this rule like any other. `colorama`, which the test
   runner needs on Windows only, is the first such package.
3. *Dual licences.* A package offered under a choice (`A OR B`) passes if
   one choice is allowed — `cryptography`, `blake3` and `tuf` are such
   cases — and the notices record the licence relied on. Where every part
   applies (`A AND B`), every part must be allowed.
4. *Metadata that is not an SPDX identifier.* A licence classifier or a
   plain licence name is mapped to its SPDX identifier [R-SPDX] in a
   reviewed table kept with the exceptions file. Blank metadata fails until
   a manual determination is recorded there: what was inspected, the
   conclusion and the date. `sigstore-models` is the first: release 0.0.6
   declares no licence, and the licence file in its wheel is the MIT
   licence. A determination is the record of one inspection. It names the
   version that was inspected and the licence entries its metadata gave,
   and it settles that release with those entries only: for another
   version, or other entries, the gate fails until the licence file has
   been read again.
5. *Generate attribution.* `THIRD_PARTY_NOTICES.md` (name, version, licence,
   and the copyright notice where the bill of materials carries one) is
   generated from the same bill of materials; the build fails if the
   committed file is stale.
6. *Credit upstream prominently.* The README names and links the upstream
   library, its specification and Sigstore near the top; `NOTICE` credits
   them; `CITATION.cff` [R-CFF] lists them as the works this one builds on.
7. *Cite what informed the design.* `docs/references.md` lists every
   standard, specification and paper with version, date and link.
8. *No unrecorded copying.* Code, test material or text taken from elsewhere
   carries a header naming its source, version or commit, and licence, and
   is listed in `NOTICE` and the notices file. Copied files keep their
   original notices and say what was changed. Vendored test vectors live
   under `tests/vectors/<source>/` beside the source's licence file. Copied
   material is held to the same rule as dependencies.
9. *No implied endorsement.* Third-party names appear only in factual
   statements — "compatible with", "designed to align with" — and the
   project describes itself as independent. No third-party logos.
10. *Exceptions expire.* Each is re-confirmed when its package's major
    version or licence changes; the gate fails if the recorded licence no
    longer matches.

Contributions, sign-off and `Assisted-by:` trailers are ADR 0010.

### Material to be copied

| Material | Pinned at | Terms | Within the rule? |
|---|---|---|---|
| NIST ACVP-Server ML-DSA sample vectors [R-ACVP-MLDSA] | commit `c719d09` (tag v1.1.0.44) | NIST's own notice: may be used, copied and distributed if the notice is kept and NIST acknowledged | **No — needs the owner's ruling** |
| Wycheproof vectors [R-WYCHEPROOF] | commit `c0cfeee` | Apache-2.0 | Yes |
| Test vectors printed in RFC 6979, RFC 9881 and (for the experiment) RFC 10073 | the published RFC text | IETF Trust legal provisions | **To be confirmed — likely needs the owner's ruling** |
| The upstream library's test cases and test data [R-MT] | the commit pinned in ADR 0006 | Apache-2.0, copyright The Sigstore Authors | Yes — recorded for the owner's confirmation |
| The specification's JSON schemas, test vectors and conformance suite [R-OMS], [R-OMS-CONFORMANCE] | commit `91bf841`, moved with the pin | Apache-2.0 | Yes — recorded for the owner's confirmation |
| Sigstore's draft definition of bundle version 2, if a reference copy is kept for the drift check [R-SIGSTORE-BUNDLE-V2] | commit `755809c` | Apache-2.0 | Yes — recorded for the owner's confirmation |
| The code of conduct's text [R-COVENANT] | version 3.0 | CC BY-SA 4.0 | **No — and it is not copied.** `CODE_OF_CONDUCT.md` adopts the text by link (ADR 0010), so no licence question arises for it |

Nothing in the first or third row is copied before the owner rules. The
last row is not copied at all.

### Consequences

* Good: one machine-checked source of truth, the bill of materials, drives
  the gate, the notices and the evidence pack.
* Good: every departure from the owner's rule is visible, scoped to one
  package and approved by name.
* Bad: extending the upstream library enlarges the licence surface. Five of
  the twelve exceptions arrive through its dependency tree.
* Bad: the tools that enforce this policy needed four exceptions of their
  own before there was a bill of materials to gate on.
* Bad: a strict gate will block a routine dependency update whenever a new
  licence appears, until the owner rules. That is the intended behaviour.
* Bad: the generated notices name no copyright holder today. The
  bill-of-materials tool reports no copyright notices for Python packages,
  so every entry carries one fixed sentence that points to the licence file
  distributed with the package. The generator does not read licence files
  and flags nothing. Real notices need either the tool's option that
  gathers licence texts, with the notices extracted from them, or
  completion by hand; neither is built. This matters from the first
  runtime dependency on, since attribution is owed for what is distributed.
* Bad: a manual determination has to be made again whenever its package
  moves to another version. That is the price of a record that says what
  was actually read.
* Bad: the notices describe the platform the bill of materials is written
  on. A package installed on another platform only is judged by the gate
  but is not listed in them.

### Confirmation

* CI job `licences` writes the bill of materials and fails on a disallowed
  licence, on a package with blank metadata and no recorded determination,
  on a determination made for another version or for other metadata, on a
  locked package that neither the bill of materials nor a determination
  covers, and on an exception whose recorded licence no longer matches;
  the tests of the gate inject each of these.
* The same job fails when `THIRD_PARTY_NOTICES.md` is stale.
* CI job `headers` fails on a Python or shell file without the header.
* Review checklist item on every pull request that changes a dependency or
  copies material.

## Pros and cons of the options

| Option | Good | Bad |
|---|---|---|
| 1. The four licences only | Simplest rule. | Cannot be met: it excludes Hypothesis, which the brief requires, `cffi`, which the cryptographic library requires, and five packages the upstream library brings. |
| 2. Four licences plus exceptions by name (chosen) | Every exception is one package, visible and approved. Machine-checkable. | The exceptions file must be maintained; more stops for the owner. |
| 3. A wider list of licences | Fewer stops. | Admits any future package under those licences without the owner seeing it. Withdrawn by the ruling of 2026-12-09. |
| 4. Category rule | Fewest stops. | "Permissive" becomes a judgement made by tooling; weakens stop-and-ask. |

## More information

* Amended on 2026-12-13, after the review of the pipeline, in three places
  whose wording the owner had approved that day: rule 2 (the gate also
  compares the lockfile with the bill of materials), rule 4 (a manual
  determination settles one release with the metadata it had), and rule 5
  with the consequences (what the generated notices hold, and that today
  they name no copyright holder). The changes make the rules stricter or
  describe the generator as it is; they are put to the owner with the pull
  request that builds the pipeline.
* Licence-check data: resolved with `uv` for CPython 3.12 on 2026-12-05
  (tooling and cloud packages) and 2026-12-09 (the upstream library,
  release 1.1.1). The lockfile was first built on 2026-12-13, with the
  development tools only; from then on licences are read from the bill of
  materials, not from this record, and the exceptions and manual
  determinations are kept in `licence-policy.toml`.
* Release 1.1.1 of the upstream library imports `certifi` and pyOpenSSL
  without declaring them; its main branch declares both. The pin is ADR 0006.
* Related: ADR 0001 (tooling), ADR 0002 (cryptographic library), ADR 0006
  (relationship to the upstream format), ADR 0010 (contribution policy),
  ADR 0011 (release signing).
* References: [R-SPDX]; [R-MPL2] §§ 1.10, 3.3; [R-APACHE2] § 4; [R-CFF];
  [R-CYCLONEDX].
