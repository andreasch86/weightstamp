# weightstamp

> Pre-release reference implementation. Not independently audited. Not for production use. Provided as is, without warranty.

[![Project Status: Concept – Minimal or no implementation has been done yet, or the repository is only intended to be a limited example, demo, or proof-of-concept.](https://www.repostatus.org/badges/latest/concept.svg)](https://www.repostatus.org/#concept)
[![Licence](https://img.shields.io/github/license/andreasch86/weightstamp)](LICENSE)
[![Python 3.12+ (target)](https://img.shields.io/badge/python-3.12%2B%20(target)-blue)](docs/plan.md)
[![Independent audit: none](https://img.shields.io/badge/independent%20audit-none-red)](docs/assurance/limitations.md)
[![Last commit](https://img.shields.io/github/last-commit/andreasch86/weightstamp)](https://github.com/andreasch86/weightstamp/commits/main)
[![CI](https://github.com/andreasch86/weightstamp/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/andreasch86/weightstamp/actions/workflows/ci.yml?query=branch%3Amain)
[![CodeQL](https://github.com/andreasch86/weightstamp/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/andreasch86/weightstamp/actions/workflows/codeql.yml?query=branch%3Amain)

<sub>Badges state facts only. The CI and CodeQL badges show the latest run
of those workflows on `main`; they have nothing to report until the pull
request that adds the workflows is merged. There is no coverage badge: the
build fails unless every line and branch is covered, so the figure is 100 %
or there is no build.</sub>

## What it is

`weightstamp` is a free, fully open-source Python 3.12 reference
implementation that adds quantum-resistant signing and verification to
machine-learning model artefacts. It extends the
[OpenSSF model-signing library](https://github.com/sigstore/model-transparency)
and, outside one clearly labelled experiment, creates no signature format
of its own. The aim is to help the community and to offer the work
upstream. The licence is Apache 2.0, and there is no paid layer.

It is an independent project. It is not an OpenSSF or Sigstore project, and
neither has reviewed or endorsed it.

## Credit

This project builds on:

* the [OpenSSF model-signing library](https://github.com/sigstore/model-transparency)
  (package [`model-signing`](https://pypi.org/project/model-signing/),
  copyright The Sigstore Authors, Apache 2.0), whose hashing, manifest and
  signed statement it reuses;
* the [OpenSSF Model Signing specification](https://github.com/ossf/model-signing-spec);
* Sigstore's [bundle formats](https://github.com/sigstore/protobuf-specs),
  which carry the signatures.

## Status

**Foundations. Nothing signs or verifies yet.** This repository holds the
plan, the shared glossary, the decision records, and a review of what the
upstream projects have already done and planned. The code so far is a
scaffold: the `weightstamp` command prints the notice above and its version
and does nothing else. Around it are the checks that all later work has to
pass. A five-minute quick start will be added here when there is something
to run.

## What it will do

* **Commands:** `sign`, `verify` and `inspect` (a small `keygen` for local
  keys is proposed).
* **Two signatures by default.** Post-quantum algorithms are designed to
  withstand a future large quantum computer, which could break today's
  traditional signature algorithms; they are also much newer. Signing with
  one of each keeps a model protected if either kind is later broken,
  provided the verifier insists on both. One traditional signature, ECDSA
  P-384, in the upstream library's current format, designed so that today's
  upstream tools can verify it. One post-quantum signature, ML-DSA-87, in a
  second file that follows Sigstore's draft of its next bundle format
  (version 2). That draft is still marked unstable, so this part is
  experimental.
* **Verification checks every signature present**, and by default requires
  both a traditional and a post-quantum signature to be valid.
* **Algorithms are chosen by policy**, never hard-coded.
* **An experimental RFC 10073 mode** that combines the two algorithms into
  one composite signature. It is off unless explicitly enabled and is not
  proposed upstream. No upstream format can carry such a signature, so the
  experiment would keep it in a private file of its own.
* **Keys** in local files first, then in Google Cloud Key Management
  Service.

## Known limitations

* The two signature files are separable: delete one and the other still
  verifies on its own. The protection of having both exists only where the
  verifier's policy requires both. An unmodified upstream verifier checks
  the traditional signature only.
* The post-quantum file follows an unstable upstream draft. No upstream tool
  verifies it today, and it may have to change when the draft does.
* Upstream's formats use SHA-256, which caps strength below the level
  ML-DSA-87 is designed for.
* The project was written with AI assistance and has had no independent
  security review. No published audit was found of the ML-DSA code in the
  library it relies on.
* The project is *designed to align with* the standards it names. It makes
  no claim of certification, validation, audit or compliance.

The full list is in [docs/assurance/limitations.md](docs/assurance/limitations.md).

## Where to start

| Document | Purpose |
|---|---|
| [docs/plan.md](docs/plan.md) | The plan, the owner's rulings, milestones and backlog |
| [docs/glossary.md](docs/glossary.md) | The shared language used in code, tests and documents |
| [docs/decisions/](docs/decisions/) | Architecture decision records (MADR) |
| [docs/upstream/review-2026-12-09.md](docs/upstream/review-2026-12-09.md) | What exists upstream, what is planned, and where this project can help |
| [docs/assurance/algorithm-status.md](docs/assurance/algorithm-status.md) | Dated review of which algorithms have no known break |
| [docs/assurance/limitations.md](docs/assurance/limitations.md) | What the project does not do and does not claim |
| [docs/references.md](docs/references.md) | Every standard, specification, paper and upstream source relied on |

## Development

[CONTRIBUTING.md](CONTRIBUTING.md) says how to contribute and gives the
command for every check. In short: [uv](https://docs.astral.sh/uv/)
installs the locked tools with `uv sync --locked --python 3.12`, and
`uv run --locked pytest` runs the tests, which fail below 100 % line and
branch coverage; nothing is excluded from that figure. Contributions need
a Developer Certificate of Origin sign-off, and AI assistance is disclosed
in the commit. Every pull request has to pass the `ci-gate` check, and the
project owner merges.

To report a vulnerability, follow [SECURITY.md](SECURITY.md); please do not
open a public issue. The [code of conduct](CODE_OF_CONDUCT.md) applies to
everyone taking part. [CITATION.cff](CITATION.cff) says how to cite the
project and the upstream work it builds on.

## Licence

Apache License 2.0; see [LICENSE](LICENSE) and [NOTICE](NOTICE). Copyright
The weightstamp Authors.
