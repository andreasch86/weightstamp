# weightstamp — plan

A free, fully open-source Python 3.12 reference implementation of
quantum-resistant signing and verification for machine-learning model
artefacts, built as an extension of the OpenSSF model-signing library. The
aim is to help the community and to offer the work upstream.

**Status:** approved 2026-12-13 · **Brief replaced, upstream reviewed and
rulings recorded:** 2026-12-09 · **Earlier research and rulings:** 2026-12-05
and 2026-12-06

**Read with:** [`glossary.md`](glossary.md) ·
decision records [0001](decisions/0001-language-and-tooling.md),
[0002](decisions/0002-cryptographic-library.md),
[0003](decisions/0003-hybrid-signatures.md),
[0004](decisions/0004-licensing-and-attribution-policy.md),
[0009](decisions/0009-coverage-policy.md),
[0010](decisions/0010-contribution-policy.md) ·
[upstream review](upstream/review-2026-12-09.md) ·
draft proposal (delivered to you as a file; not published) ·
[algorithm status](assurance/algorithm-status.md) ·
[limitations](assurance/limitations.md) · [references](references.md)

This plan replaces the one written for the earlier brief. Your first task,
the upstream review, is done (section 2). You created the public repository
on 2026-12-09 and asked for the documents to be committed to `main`;
section 9 records what was pushed. On 2026-12-13 you approved this plan,
the glossary and decision records 0001 to 0004, and asked for the pipeline
and the board, the next step in your order of work. The first pull request
brings them: the package scaffold, the quality gates, the workflows, the
community files and the board script (section 10 marks its items). No
signing or verification code exists yet.

`weightstamp` is an independent project that extends and credits the OpenSSF
model-signing library. It is not an OpenSSF or Sigstore project, and neither
has reviewed or endorsed it.

## 1. Settings

| Setting | Value |
|---|---|
| GitHub owner | `andreasch86` |
| Repository, package, import and command name | `weightstamp` |
| Copyright holder | The weightstamp Authors |
| Visibility | public from the first commit |
| Licence | Apache 2.0; free and fully open source; no paid layer |
| Language | Python 3.12 |
| Commands | `sign`, `verify`, `inspect` |
| First cloud key provider | Google Cloud Key Management Service |
| Upstream | the OpenSSF model-signing library (repository `sigstore/model-transparency`, package `model-signing`) and its specification (`ossf/model-signing-spec`), and Sigstore's bundle formats (`sigstore/protobuf-specs`) |

## 2. First task: the upstream review

Done on 2026-12-09, before any code. In three sentences:

| Question | Finding |
|---|---|
| What exists | The upstream library (release 1.1.1, October 2025) signs with ECDSA P-256, P-384 and P-521 only and has no public extension point for a new signer; the one earlier attempt at ML-DSA, pull request #596, was closed unmerged in January 2026, and its issue, #595, is still open [R-MT-595], [R-MT-596]. |
| What is planned | Sigstore said in October 2026 that it will support ML-DSA only, in a new bundle version 2 that is still an unreleased draft marked unstable, with no hybrid signatures inside a bundle and the transition policy left to applications [R-SIGSTORE-PQC-BLOG], [R-SIGSTORE-PQC], [R-SIGSTORE-BUNDLE-V2]; the model-signing maintainers' position, as relayed, is that post-quantum support should arrive through Sigstore's Python client, and the specification has no post-quantum text. |
| Where this project can help | The library's own offline methods (signing with a key or a certificate) do not go through that client; the specification has no mapping onto bundle version 2, no ML-DSA entry in its algorithm registry and no test vectors [R-OMS-REGISTRY]; and no one was found to have specified how a verifier should treat a model that carries both a traditional and a post-quantum signature. |

The full findings, what not to duplicate and the limits of the review are in
the [upstream review](upstream/review-2026-12-09.md). One limit matters
throughout: discussions on issues and pull requests could be read only
through a tool that summarises pages, so every position attributed to a
maintainer is "as relayed" until it has been re-read at source.

The draft proposal (delivered to you as a file, not published; section 9)
is briefing notes, not a
message to paste: Sigstore's policy on AI assistance, which covers the
library's repository, requires contributors to disclose such assistance and
not to let AI speak for them [R-SIGSTORE-AI-POLICY]. **You must rewrite it
in your own words and post it personally**, as a comment on the existing
issue #595. Nothing has been posted, commented or opened on any other
project, and I will not do so.

## 3. Your rulings, and what is still to come

| Date | Ruling |
|---|---|
| 2026-12-06, confirmed 2026-12-09 | **Name:** `weightstamp`. |
| 2026-12-06, confirmed 2026-12-09 | **Default pairing:** ML-DSA-87 + ECDSA P-384. This amends the algorithms named in hard rule 2, which says ML-DSA-65 + Ed25519. |
| 2026-12-09 | **Copyright holder:** The weightstamp Authors. |
| 2026-12-09 | **How the hybrid is realised:** two separate single-signature files over the same model — one ordinary ECDSA P-384 signature in today's upstream format, which stock upstream tools can verify, and one ML-DSA-87 signature. Verification checks every signature present; policy can require both. In addition, the RFC 10073 composite combiner is permitted only as a clearly separate experiment: not the default, off unless explicitly enabled, never proposed upstream, labelled experimental everywhere. |
| 2026-12-09 | **Licences:** the rule stays MIT, BSD-2-Clause, BSD-3-Clause and Apache-2.0. Admitted by name only: `cffi` (MIT-0), `typing_extensions` (PSF-2.0), `certifi` (MPL-2.0), `dnspython` (ISC), `email-validator` (Unlicense), `hypothesis` (MPL-2.0), `pathspec` (MPL-2.0) and `sigstore-models` (MIT licence file, blank metadata). The wider list approved on 2026-12-06 is withdrawn. Anything else — including `fqdn` or any other tool dependency that turns up when the lockfile is built — stops the build and comes back to you. |
| 2026-12-09 | **Sign-off and merging:** you review and merge every pull request, and the merge carries your own Developer Certificate of Origin sign-off. Commits written with AI assistance carry an `Assisted-by:` trailer. The AI assistant never adds `Signed-off-by`. |
| 2026-12-13 | **Four more licence exceptions, by name:** `fqdn` (MPL-2.0), `isoduration` (ISC), `chardet` (0BSD) and `defusedxml` (PSF-2.0), for development only and never distributed, so that the bill-of-materials tool and the vulnerability auditor may enter the lockfile. The named exceptions now number twelve (ADR 0004). Anything else still stops the build and comes back to you. |
| 2026-12-13 | **Board upkeep:** you keep the Projects board current by re-running the board script at each milestone report. No token is stored and no workflow touches the board. |

**Rulings still to come**, each brought to you before the work it governs:

| Ruling | Record and timing | The question |
|---|---|---|
| Hash function | ADR 0005, before any signing code | Upstream fixes SHA-256 for the model's root digest and for the signing input of bundle version 2, which caps collision strength below the level ML-DSA-87 is designed for. Changing it on our own would be a new format (hard rule 2). I expect to recommend following upstream, stating the cap as a limitation and raising it there. |
| Licence terms of copied material | ADR 0004, before anything is copied | NIST's test vectors carry NIST's own notice, and vectors printed in RFCs the IETF Trust's terms; neither is one of the four licences. Upstream's test cases and the specification's schemas and test suite are Apache-2.0; copying them in is recorded for your confirmation. The Contributor Covenant's text is offered under CC BY-SA 4.0, also outside the four: either you admit it by name, or `CODE_OF_CONDUCT.md` links to it instead of copying it. |
| Contribution policy | ADR 0010, with the first pull request | The record turns your ruling of 2026-12-09 on sign-off and merging into rules the build checks, and adds the merge method, the repository settings and the code of conduct adopted by link. It is proposed; merging that pull request approves it. |
| The licence identifier of `defusedxml` | ADR 0004, with the first pull request | Your ruling of 2026-12-13 names its licence as PSF-2.0, which is what its licence file is. Its metadata says only "PSFL", which the bill-of-materials tool reports as `Python-2.0`, so that is the identifier the exceptions file has to record. Confirm that the exception stands as recorded. |
| Any further dependency licence | As each arises | One is in sight (ADR 0004): `mldsa` (CC0-1.0 or 0BSD), the test-only independent verifier. It is replaced by something that needs no exception, or brought to you by name. The four packages that the bill-of-materials tool and the vulnerability auditor needed were settled on 2026-12-13 (table above). |

**Smaller defaults I will apply unless you object:**

| Default | Reason or alternative |
|---|---|
| A small fourth command, `keygen`, for local-file keys | A five-minute quick start needs keys. The alternative is documented `openssl` commands (OpenSSL 3.5 or later). |
| Intel macOS and 32-bit Windows are unsupported | The cryptographic library no longer ships wheels for them. |
| `CITATION.cff` names The weightstamp Authors, the copyright holder, and no person | No personal name or address is published until you give me the one you want. |
| The "Cloud keys" milestone needs a Google Cloud project from you | Two software-protected keys (about US$0.12 a month at the published rate) and permission for a workload-identity link from GitHub Actions. |
| The upstream library is pinned to a known-good commit, or to its next release | Its last release is over a year old, and a maintainer is reported as saying a new one is needed to carry the proper dependencies. The pin is recorded in ADR 0006. |
| The public repository starts from one new first commit; the earlier local history is not published | The local history was written for the earlier brief (section 9). The alternative is to publish it as it is. |
| The draft proposal is delivered to you as a file and left out of what is pushed until you have posted your own text | Published beside your own comment, an AI-drafted one could be read as AI speaking for you (section 9). The alternative is to publish it with the other documents. |

## 4. The design in brief

Approving the plan approves this direction; sections 5 to 7 give the detail.

| Point | Proposed |
|---|---|
| Shape | A separate Apache-2.0 Python package that depends on the upstream `model-signing` library and reuses its hashing, manifest and signed statement, so what is signed is upstream's own content. It adds ML-DSA to two of the ways of signing that the library implements itself: with a key the signer manages (the *key* method) and with a certificate from the signer's own certificate authority (the *certificate* method). It leaves alone the hardware-token method and the method that goes through Sigstore's public service, which Sigstore's own client is expected to cover. |
| Formats | No new format. The traditional signature is produced by upstream code, unchanged, in today's format. The ML-DSA signature follows Sigstore's bundle version 2 and its signing input exactly as upstream defines them; that draft is unstable, so this path is experimental. ML-DSA is never put into today's bundle version: Sigstore's Go client refuses it. |
| Hybrid, and its known weakness | Two signature files plus policy, as you ruled (ADR 0003). Signing writes both by default; verification checks every signature present and by default requires one traditional and one post-quantum signature, both valid. Policy, never code, chooses the algorithms. The weakness: two files are separable — delete one and the other still verifies on its own — so protection rests on the verifier's policy requiring both, and a stock upstream verifier given only the traditional file accepts it. This is the policy gap to raise upstream. |
| Strength of ML-DSA | ML-DSA comes in three strengths (parameter sets): 44, 65 and 87. The default here is the strongest, ML-DSA-87, used with a key the signer manages. Sigstore's public transparency log, which records signatures, currently accepts only ML-DSA-44; this project does not send signatures to that log. |

**Not doing:** post-quantum signing through Sigstore's public services —
"keyless" signing, where a short-lived certificate tied to a sign-in
identity replaces a long-lived key, and "logged" signing, where each
signature is recorded in a public transparency log; any new bundle or
envelope format (the file the composite experiment would need is the one
open question, section 5); hybrid or composite signatures inside a bundle
as a proposal; a new test harness; a second issue on the library (the topic
stays on #595; a separate issue on the specification is raised only if the
maintainers welcome it, section 10).

## 5. Rules that could not be met as written

Your six hard rules, in short: (1) never implement cryptographic primitives;
maintained libraries only — the Python `cryptography` package, version 48 or
later, for ML-DSA; (2) extend the OpenSSF model-signing library and its
signature format, never a new format, and where hybrid signatures (ML-DSA-65
plus Ed25519) do not fit, document the gap and raise it upstream; (3)
verification checks every signature present, and policy chooses the
algorithms; (4) never claim certification, validation, audit or compliance;
(5) the pre-release notice at the top of the README and in the command-line
help; (6) if a rule cannot be met, stop and ask. Rules 3 to 6 are met as
written. The conflicts:

| Rule or requirement | Conflict | Handling |
|---|---|---|
| 1 — no home-made primitives | RFC 10073 calls a composite signature scheme a "primitive", and no maintained Python library ships it; building one means owning the code that joins two library signatures | **Ruling.** Not in the default path. Permitted only as a labelled experiment: own module, off unless explicitly enabled, library calls only, checked against the RFC's test vectors, never proposed upstream (ADR 0003) |
| 2 — no new format, in the experiment | When switched on, the experiment has to store a composite signature, and no upstream format can carry one | Not covered by your ruling on the experiment. Proposed: a private file, named and typed as experimental, that no upstream tool reads; never described as a format and never offered upstream (ADR 0003, term 8). Say if you would rather the experiment wrote no file at all |
| 2 — the algorithms named | Ed25519's standing has been uncertain since early December 2026 ([algorithm status](assurance/algorithm-status.md)) | **Ruling.** Default pairing ML-DSA-87 + ECDSA P-384 |
| 2 — hybrid signatures and the format | They do not fit: a bundle carries exactly one signature, and Sigstore has declined hybrid signatures inside a bundle [R-SIGSTORE-BUNDLE], [R-SIGSTORE-PQC] | **Ruling.** Two separate signature files plus a verifier policy that requires both. The gap — no upstream verification policy or file layout for two signatures — is documented in ADR 0003 and ADR 0006 and raised in the draft proposal (its question 4) |
| 2 — "extend the library" | The library has no public extension point for a signer, and its last release is over a year old | A separate package that depends on upstream; new code written as upstream-shaped pieces, each small enough to offer as one pull request (section 6); the dependency pinned (ADR 0006) |
| 2 — "its signature format" | Post-quantum signatures belong in bundle version 2, an unreleased draft marked unstable [R-SIGSTORE-BUNDLE-V2] | Follow the draft exactly; label that path experimental; keep it behind a port; re-synchronise when the draft changes (section 9) |
| Licensing — MIT, BSD and Apache 2.0 only | Twelve packages that the brief, the tooling or the upstream library require fall outside those licences | **Ruling.** Twelve exceptions admitted by name, eight on 2026-12-09 and four more on 2026-12-13 (ADR 0004); anything else stops the build |
| Testing — official NIST known-answer vectors | The library signs only with fresh randomness, so NIST's signature-*generation* vectors cannot be reproduced byte for byte | Run the official key-generation and verification vectors; use the generation vectors as verification cases; evidence signing by round trips and an independent verifier. Stated in the limitations |
| GitHub — create the public repository with `gh` | GitHub refused the request from this session, and the session may only create private repositories | You create the empty public repository; I do everything after that (section 9) |
| GitHub — Projects board | Needs a token with the `project` scope, which this session does not have [R-GH-PROJECTS], so I can neither create the board nor keep it current (order of work, step 4) | **Ruling (2026-12-13).** I prepare a one-command script; you run it once to create the board and again at each milestone report to bring it up to date (section 9) |
| Contributions — sign-off | A sign-off is a personal declaration under the Developer Certificate of Origin [R-DCO]; an AI assistant cannot make one, and most commits here are written with AI assistance | **Ruling.** You review and merge every pull request and the merge carries your sign-off; AI-assisted commits carry `Assisted-by:`; the assistant never adds `Signed-off-by` (ADR 0010) |
| Standards mapping — CNSA 2.0 | CNSA 2.0 names ML-DSA-87 with no hybrid, and SHA-384 or SHA-512 for hashing; the default here is a hybrid and upstream's formats use SHA-256 [R-CNSA2-PKIX] | The mapping records alignment of algorithm choice only — the post-quantum signature uses the parameter set the scheme names — and says plainly what falls outside it. Never a claim of compliance |

The rows marked **Ruling** carry your rulings (section 3). The others have
not been ruled on: approving this plan approves the handling shown for each.
Tell me if you want any handled differently.

## 6. Architecture

Domain-driven design with ports and adapters, built around the upstream
library. Bounded contexts never import one another; they meet only through
the shared kernel and the composition root.

```
src/weightstamp/
  kernel/        shared kernel: pure values and the published language —
                 Digest, Manifest, Statement, identifiers, failure reasons
  contexts/      one package per bounded context: policy (Algorithm Policy),
                 keys (Key Management), signing, verification, provenance.
                 Each has domain/ (pure: no input/output, no third-party
                 imports), application/ (use cases and the ports they need)
                 and adapters/ (implementations of those ports)
  upstream/      the only code that imports model_signing: an
                 anti-corruption layer over upstream's hashing, manifest,
                 statement and today's bundle; also the bundle version 2
                 codec, which follows Sigstore's draft
  crypto/        the only code that imports cryptography
  experimental/  the RFC 10073 combiner; unreachable unless the experimental
                 switch is set (ADR 0003)
  cli/           command-line adapter (ADR 0001)
  bootstrap.py   composition root: the only place adapters are wired
```

Enforced by `import-linter` with four contracts: (1) layers inside every
context — adapters above application above domain; (2) independence between
contexts; (3) the command line and composition root above everything;
(4) import bans — `model_signing` outside `weightstamp.upstream`;
`cryptography` outside `weightstamp.crypto`; `google.*` outside the Cloud
KMS provider adapter; `hashlib`, network or file modules in any `domain` or
`application` package or the kernel; and, once the experiment exists,
`weightstamp.experimental` anywhere but the composition root.

**Ports** (owned by the application layers): `KeyProvider` → a signing
handle that never reveals a private key; `SuiteSigner` / `SuiteVerifier`;
`ArtefactSource` (walk and hash a model, with upstream's hashing behind it);
`BundleCodec`, with two codecs — today's format, through upstream's code,
and bundle version 2 for ML-DSA; `BundleStore` (the storage adapter: reads
and writes the signature files); `TrustStore`; `PolicySource`; `Clock`. Key
providers sit behind an anti-corruption layer: a key reference is a URI
(`file:…`, `gcpkms://…`), and a provider returns a handle offering
`algorithm`, `public_key()` and `sign(message)`; ADR 0007 fixes the shape.

**SOLID, as applied here.** One use case per application service (*single
responsibility*). A new suite, codec or key provider is added by registering
an adapter and a policy entry, not by editing domain code (*open/closed*).
Every key provider passes the same contract suite (*Liskov substitution*).
Ports are small — a signing handle offers three operations (*interface
segregation*). Application layers own the ports and adapters depend inwards,
enforced by `import-linter` (*dependency inversion*).

**Structured for upstream.** Upstream has no public extension point for
signers, so the new signers and verifiers live here, as *upstream-shaped
pieces*: one small module per piece in `crypto/` and `upstream/`, working on
bytes and upstream's own types, importing nothing from `contexts/`,
following upstream's coding conventions and carrying an Apache-2.0 header
[R-MT-CONTRIB]. Each could be offered as one pull request well under 1,000
lines: ML-DSA key handling; the signing input of bundle version 2, with test
vectors; its unlogged-key and, later, certificate layouts; the
exactly-one-signature check; a "require all" verification policy. The
statement builder and today's bundle code are private modules upstream — one
reason for the pin and for confining them to `upstream/`.

**The signature files** (ADR 0006, written before that code). Signing a
model writes two files beside it, never inside it; together they are the
model's signature set.

| File | In plain words |
|---|---|
| Traditional | What upstream's tool writes today: a Sigstore bundle of today's version, holding the statement — the list of every file in the model with its digest — in a signed wrapper (a DSSE envelope) with one ECDSA P-384 signature. It keeps upstream's default name, `model.sig`; a stock upstream tool verifies it when given that path (upstream's `verify` always takes the signature's path explicitly). |
| Post-quantum | A bundle of Sigstore's draft version 2, holding the same statement and one ML-DSA-87 signature made over the short signing input that the draft defines. It carries no copy of the public key: the verifier supplies the key from its own trust store. |

Each file is checked against the model on disk, so a file taken from another
model is rejected. The second file's name and the layout of the pair are
provisional: they follow whatever upstream's open discussion on several
signed claims per model settles, and until then ours is a gap recorded in
ADR 0006.

**Provenance** (ADR 0012, written before that code). Upstream's predicate
allows no extra fields, so provenance cannot ride inside the model-signing
statement. It is a second statement — producer, materials, training-data
manifest — carried in an existing predicate type, the SLSA provenance
predicate first, and signed in the same way. If no existing predicate fits,
I stop and ask before defining one of our own, which would be a new format
under hard rule 2. Where the second statement and its signatures are stored
follows upstream's open discussion on several signed claims per model and is
provisional until then (ADR 0012).

## 7. Testing

Test-first, visibly: for every behaviour, a `test:` commit that fails, then
the `feat:` or `fix:` commit that passes it, then optional `refactor:`. A CI
job replays each pull request's commits and fails it if any `feat:` or
`fix:` commit is not directly preceded by a `test:` commit whose tests fail
at that commit and pass at the next. Its record goes into the evidence pack.

| Layer | What |
|---|---|
| Unit | Domain and application code against in-memory fakes |
| Property (Hypothesis) | Any file tree signs and verifies; any single-bit change to an artefact, statement, signature file or trusted key is rejected; manifest ordering is canonical |
| Known-answer | NIST ACVP ML-DSA key-generation and verification vectors [R-ACVP-MLDSA]; Wycheproof vectors for ML-DSA and ECDSA P-384 [R-WYCHEPROOF]; RFC 6979 for deterministic ECDSA P-384 [R-RFC6979]; RFC 10073 Appendix E for the experiment only [R-RFC10073]. No published vectors exist yet for the signing input of bundle version 2; producing some that others can check is part of the upstream work (section 10) |
| Tamper | Changed, added or removed file; swapped signature; downgraded algorithm; missing half of a hybrid (one of the two signature files removed); an extra signature in an envelope; an ML-DSA signature presented in today's bundle version; untrusted key; malformed bundle — each must fail for the *named* failure reason (ADR 0003) |
| Provider contract | One suite that every key provider must pass (local file, Cloud KMS fake) |
| Independent verifier | Our ML-DSA signatures verify under a second, independent implementation (a verify-only, test-only dependency whose licence needs your ruling, section 3) |
| Compatibility with upstream | Upstream's own test cases and the specification's test suite run against our adapter [R-OMS-CONFORMANCE]; our traditional signature file verifies with the stock upstream tool; models signed by upstream verify with ours, under an explicit non-default policy, because they carry no post-quantum signature |
| End-to-end | The README quick start is executed in CI, verbatim |
| Live cloud keys (opt-in) | Real Cloud KMS keys, run on demand and before release |

Coverage: 100 % line and branch over the package and the development
tools, enforced in CI, with no exclusions of any kind; `# pragma: no cover`
has no effect, and the experimental module is held to the same gate. The
two structural exclusions first proposed here — function bodies that are a
bare `...`, and `if TYPE_CHECKING:` import blocks — were not taken: the
code is written so that neither is needed (ADR 0009). Any exclusion needs a
decision record of its own and your ruling.

## 8. Documentation and evidence pack

| Path | Content |
|---|---|
| `docs/` | `plan.md`, `glossary.md`, `references.md` |
| `docs/architecture/` | Mermaid diagrams: system context, containers, components, domain model, sequences for sign and verify, data-flow threat model |
| `docs/decisions/` | 0001 language and tooling · 0002 cryptographic library · 0003 hybrid signatures · 0004 licensing and attribution · 0005 hash function · 0006 relationship to the upstream format · 0007 key provider design · 0008 crypto-agility policy · 0009 coverage policy · 0010 contribution policy · 0011 release signing · 0012 provenance format · 0013 documentation site |
| `docs/assurance/` | Threat model, standards mapping, algorithm status, limitations, cryptographic and software bills of materials (CycloneDX), test evidence report |
| `docs/upstream/` | The review and later notes for upstream; the draft proposal joins them only once you have posted your own text (section 9) |
| `docs/reports/` | One short report per milestone |
| `README.md` | Opens with the rule-5 notice, word for word: "Pre-release reference implementation. Not independently audited. Not for production use. Provided as is, without warranty." The same notice appears in the command-line help. Then what the project is, prominent credit to upstream, a five-minute quick start and the known limitations |
| `LICENSE`, `NOTICE` | Apache 2.0. The notice names The weightstamp Authors and credits upstream. Every source file carries a licence header naming The weightstamp Authors (text in ADR 0004), checked in CI |
| `SECURITY.md` | How to report a vulnerability privately (proposed: GitHub's private vulnerability reporting, so that no e-mail address need be published); best-effort response; no guaranteed response times |
| `CONTRIBUTING.md` | Sign-off required from every contributor [R-DCO]; the test-first protocol; `Assisted-by:` trailers (ADR 0010) |
| `CODE_OF_CONDUCT.md` | Contributor Covenant 3.0 [R-COVENANT], adopted by link and not copied, so that no ruling on its licence (CC BY-SA 4.0) is needed (ADR 0004, ADR 0010) |
| `CITATION.cff` | How to cite the project; credits the upstream library prominently |
| `THIRD_PARTY_NOTICES.md` | Generated from the software bill of materials: name, version, licence, and the copyright notice where the bill of materials carries one. Today it carries none, so every entry points to the package's own licence file instead (ADR 0004) |

Every decision record is written before the code it governs and cites
entries in `references.md` (standard, version, date, link). Wording rule
throughout: "designed to align with" for standards, "compatible with" for
other projects — never certified, validated, audited or compliant, and
nothing that implies endorsement by upstream; a CI job fails on those words,
and on a few more of the same kind, wherever they appear outside a
disclaimer that is listed word for word (ADR 0001). The standards mapping
covers FIPS 204, NIST IR 8547, CNSA 2.0, the UK NCSC migration timelines,
SLSA and the NIST AI Risk Management Framework, each entry dated and tied
to a test or document.

**Attribution and licensing** (ADR 0004). A dependency's licence is checked
before it is added; a CI gate fails on anything outside the four licences
and the named exceptions, and on stale notices; code or text copied from
another project carries its source and licence in the file header and the
notices file; third-party names appear only in factual statements, without
logos.

**Algorithm watch.** Your earlier instruction, to use post-quantum
algorithms that have not been "solved" by Anthropic and OpenAI, still stands
although the new brief does not repeat it. It cannot be shown literally:
nobody outside those laboratories can check what unreleased models have
solved. What is recorded is narrower — no credible published break on a
stated date. `algorithm-status.md` is re-reviewed on named triggers, at
every release and monthly; the release job fails if the review is more than
31 days old. The suite registry names only allowed algorithms and carries
sunset dates and a review-by date (ADR 0008).

## 9. GitHub

**Where things stand (2026-12-09).** You created the public repository
`andreasch86/weightstamp` and asked for the documents to be committed to
`main` directly. That was done as fresh commits, each with an `Assisted-by:`
trailer and no sign-off; your sign-off begins with the first pull request
you merge. The earlier history, written for the previous brief (private
repository, hosted service, pricing), is neither published nor deleted. The
repository uses SHA-256 object names; whether every tool in the pipeline
supports that is checked in "Foundations".

**A correction to the first push.** It briefly included two files that an
independent review of these documents then advised against publishing: the
draft proposal — AI-drafted notes for a comment you will write yourself,
which, published beside that comment, could be read as AI speaking for you,
something upstream's policy forbids [R-SIGSTORE-AI-POLICY] — and the
outreach plan, since every push to a public repository is itself
publication, which your brief reserves to you. Both were removed from
`main` in a later commit and delivered to you as files. They remain visible
in the repository's history unless you ask for it to be rewritten, which
needs a forced push and is your decision.

**What a public repository makes available** on GitHub's free plan: branch
protection and rulesets with required checks [R-GH-BRANCHES],
[R-GH-RULESETS]; CodeQL [R-GH-CODESCAN]; dependency review
[R-GH-DEPREVIEW]; secret scanning [R-GH-SECRETS]; Pages [R-GH-PAGES]; and
artefact attestations [R-GH-ATTEST]. `main` is protected: changes arrive by
pull request only, the single `ci-gate` check is required, and you merge.
Settings that need your own hand are listed in the first pull request.

**Projects board.** I cannot create or edit a board from this session.
The first pull request brings `tools/github/create-board.sh`; you run it
(`gh auth refresh -s project` first). It finds or creates the board, makes
sure the fields Priority and Workstream (Build, Assurance, Upstream,
Outreach) exist beside the built-in Status, adds every issue, and sets the
three fields from each issue's labels and state. Running it again repeats
nothing already done. On 2026-12-13 you ruled that the board is kept
current by re-running the script at each milestone report: no token is
stored and no workflow touches the board, so between reports the board can
lag behind the issues. The script could not be run against GitHub from
this session; its first run is yours, and it has a `--dry-run` for that.

**Workflows**, with every action pinned to a commit hash:

| When | Jobs |
|---|---|
| Every pull request | lint · typing (mypy, strict) · import contracts · tests with the coverage gate · licence gate and notices · licence-header check · sign-off check · lock check and vulnerability audit · CodeQL · dependency review · secret scanning · workflow lint · compatibility tests against upstream · conventional commits and red-before-green · wording check · build with bills of materials · documentation check (relative links and reference tags resolve; the site build is added once ADR 0013 has chosen a tool) · `ci-gate`, the single required check, which depends on all of them |
| Every push to `main` | a job fails if the merge commit lacks your `Signed-off-by` (a check after the fact: it cannot stop the merge) |
| Scheduled | nightly randomised property tests · monthly algorithm-status review · upstream-drift check, which re-fetches the bundle version 2 draft and the upstream library and reports any change |
| On demand | opt-in live cloud-key tests · release, signed with the tool itself (ADR 0011) |
| Dependency updates | Dependabot for `uv`, Actions and hooks |

The first pull request builds these workflows except four jobs, which wait
for the decision records they depend on and are not present as empty jobs:
the compatibility tests and the upstream-drift check (ADR 0006), the live
cloud-key tests (ADR 0007) and the release (ADR 0011). Of the bills of
materials, the software one is written now; the cryptographic one belongs
to the "Evidence pack" milestone. ADR 0001 lists every job, built and
waiting.

**The sign-off check** cannot simply demand `Signed-off-by` on every commit,
because I never add one and your sign-off arrives only with the merge. It
checks each commit of a pull request: a commit by a person must carry that
person's `Signed-off-by`; a commit made in my session must carry
`Assisted-by:` and no `Signed-off-by`, and is covered by your sign-off on
the merge. ADR 0010 fixes the rule, including how the two kinds of commit
are told apart and how Dependabot's commits, which no person writes, are
treated.

## 10. Milestones and backlog

Each row becomes an issue with acceptance criteria, labelled by workstream
(**B**uild, **A**ssurance, **U**pstream, **O**utreach) and priority, and
linked to the board. Every milestone ends with a short report. Upstream rows
move at upstream's pace and do not hold up the others; each is prepared as a
draft for you, and you write and post it yourself, disclose the assistance
and add your own sign-off, with an issue before any pull request and every
pull request under 1,000 lines. Outreach rows are drafts only: you review
and publish all outreach personally. Because every push to a public
repository is itself publication, each outreach item has its issue but the
draft is handed to you as a file, not pushed or pasted into the issue; the
documentation site is built in CI, but only you switch on GitHub Pages and
merge or post a draft.

Items marked **first pull request** are in the pull request that builds the
pipeline (branch `claude/foundations-pipeline`, 2026-12-13). They are done
when you have merged it.

| Milestone | Stream | Item |
|---|---|---|
| **Upstream review** | U | Upstream review report and draft proposal — done |
| | U | You re-read at source the positions relayed from issue #595 and pull request #596, before you post anything upstream; the review as pushed carries them only as paraphrase marked "as relayed" |
| | U | You rewrite the proposal in your own words and post it on issue #595 |
| | U | You ask for a slot at the Model Signing meeting (every fourth Wednesday, 16:00 UTC; date to be checked on the OpenSSF calendar) |
| **Foundations** | A | ADRs 0001–0004, glossary, references, algorithm status and limitations merged — on `main` since 2026-12-09; the plan, the glossary and the four records approved 2026-12-13 |
| | A | ADR 0006 relationship to the upstream format (the pin, the gaps, the provisional file layout) — before the upstream library enters the lockfile |
| | A | ADR 0009 coverage policy (your ruling on the two exclusions), before the coverage gate is configured; ADR 0010 contribution policy, before `CONTRIBUTING.md` and the sign-off check — **first pull request**: ADR 0009 takes no exclusion, so no ruling was needed; ADR 0010 is proposed, for your approval with that pull request |
| | B | Repository scaffold, packaging, typed empty package, `--version`, the rule-5 notice in `--help` — **first pull request** |
| | A | `LICENSE`, `NOTICE`, licence headers and their check; `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `CITATION.cff` — **first pull request** (`LICENSE` and `NOTICE` on `main` since 2026-12-09) |
| | B | CI: lint, typing, import contracts, tests with the coverage gate — **first pull request** |
| | A | CI: licence gate, generated `THIRD_PARTY_NOTICES.md`, software bill of materials; canary tests proving each gate fails when it should — **first pull request**, except the canaries for the import contracts and for typing, which are still to be written (ADR 0001) |
| | A | CI: CodeQL, dependency review, secret scanning, vulnerability audit, workflow lint, wording check, sign-off check, documentation check — **first pull request** |
| | A | CI: conventional-commit check and red-before-green job; scheduled algorithm-status review and upstream-drift check — **first pull request**, except the upstream-drift check, which waits for ADR 0006 |
| | B | Dependabot; hooks; pull-request and issue templates; branch protection; labels, milestones and issues — **first pull request**: Dependabot, the hooks and the templates; branch protection is a setting you apply, listed in that pull request; labels, milestones and issues are made on GitHub, not in a pull request |
| | B | Board script, and your choice of how the board is kept current — **first pull request**: the script; you chose on 2026-12-13 to re-run it at each milestone report |
| | A | System-context and container diagrams |
| | B | Walking skeleton: one command through every layer, upstream adapter included |
| **Sign and verify** | A | ADR 0005 hash function (your ruling), ADR 0007 key provider design, ADR 0008 crypto-agility policy, ADR 0012 provenance format — each before its code |
| | A | Threat model, first version, with the data-flow diagram — before the signing and verification code |
| | B | Shared kernel (property-tested) |
| | B | Algorithm Policy context: suites, policy file, sunset dates, review-by date, refuse list; a test fails if the registry names an algorithm the status review does not allow |
| | B | Upstream adapter (hashing, manifest, statement, today's bundle); cryptographic adapter (ML-DSA-87 and ECDSA P-384, by library calls only) |
| | A | Known-answer vectors vendored with source, commit, hash and licence (after your ruling on their terms); independent-verifier check |
| | B | Provider contract suite; Key Management context; local-file provider; `keygen` |
| | B | Bundle version 2 codec and signing input (unlogged-key layout), labelled experimental and pinned to a commit of the draft; bundle store for the signature set, with strict, fail-closed parsing |
| | B | Signing context and `sign`: writes both files; every signature is verified before it is released |
| | B | Verification context, trust store and `verify`: every signature present is checked; the default policy requires both |
| | B | `inspect`: human and JSON output; warns on a flagged suite, a stale policy or an incomplete signature set |
| | B | Provenance context: producer, materials, training-data manifest |
| | B | Experimental RFC 10073 mode: own module, explicit switch, the RFC's vectors, labelled experimental in help and output |
| | B | Certificate method with ML-DSA: feasibility note first (bundle version 2 requires trusted timestamps for certificates); built only after the key method works |
| | A | Tamper-test matrix; compatibility tests against upstream |
| | A | Component, domain-model and sequence diagrams |
| | B | README five-minute quick start, executed in CI |
| **Cloud keys** | B | Google Cloud KMS provider, in this project only and not proposed upstream, where an open pull request already covers key services. Cloud key services limit how much data they will sign in one call. What bundle version 2 hands to the ML-DSA signer is a short value of fixed length, not the whole list of files, so an ordinary ML-DSA-87 key is enough and no special key type is needed; the ECDSA P-384 key signs a digest as usual |
| | B | `gcpkms://` key references; a key set across two cloud keys |
| | B | A traditional signature made by a cloud key, written in today's format (upstream has no key-service signer; design recorded in ADR 0007) |
| | B | Cloud KMS fake and live provider pass the provider contract suite; opt-in live tests with workload-identity federation in CI |
| | A | Cloud set-up guide with least-privilege roles; threat model updated for remote signers |
| **Evidence pack** | A | Threat model and limitations statement finalised; limitations linked from the README |
| | A | Standards mapping, dated and evidence-linked |
| | A | Cryptographic bill of materials; software bill of materials per release |
| | A | Test evidence report generated from CI |
| | A | ADR 0011 release signing — before the release workflow |
| | B | Release workflow: the project signs its own releases with the tool |
| | A | `references.md` complete; every decision record cites it |
| | A | An independent human review of the algorithm status review requested (whom to ask is your decision) |
| **Upstream proposal** | U | Small fix, offered first: reject an envelope that carries more than one signature, with a negative test |
| | U | Small fix: P-384 instead of P-256 in the documentation's examples |
| | U | Issue on the specification, only if the maintainers welcome it: ML-DSA in the algorithm registry, the mapping onto bundle version 2, test vectors |
| | U | Test vectors for the unlogged version-2 signature |
| | U | Mapping note: how the key and certificate methods map onto bundle version 2, and what is missing |
| | U | Verification policy for two signatures, raised inside upstream's existing discussion on several signed claims per model |
| | U | The SHA-256 cap (the root digest; the signing input of bundle version 2), raised as one point of the specification issue after your ruling in ADR 0005 — as a question, not a proposal to change upstream's formats |
| | U | Measurements (signature sizes and timings on real models) and a migration note (re-signing existing models) |
| | A | ADR 0013 documentation site — before the site draft |
| | O | Documentation site on GitHub Pages — draft |
| | O | Technical write-up — draft |
| | O | Conference talk proposal — draft |

## 11. Way of working

* Order of work: your approval of this plan, the glossary and the first
  decision records; then the repository, pipeline and board; then one
  milestone at a time, each ending with a short report (what was built, test
  evidence, open risks).
* You review and merge every pull request; pull requests are small. Proposed
  merge method (ADR 0010): a merge commit, so that the failing-test-then-fix
  history survives and the merge carries your sign-off.
* Conventional commits. Commits written with AI assistance carry an
  `Assisted-by:` trailer; I never add `Signed-off-by`. The evidence pack is
  updated as work lands, not at the end. The board is brought up to date at
  each milestone report, when you re-run the board script (your ruling of
  2026-12-13, section 9); between reports it can lag behind the issues.
* I post nothing on other projects. If a hard rule cannot be met I stop and
  ask, as in sections 3 and 5.

## 12. Open risks

| Risk | Handling |
|---|---|
| Upstream changes bundle version 2 (it changed on 2026-12-03, and a further change is open) | The codec sits behind a port and is pinned to a commit of the draft; the drift check reports changes; the path is labelled experimental, and signatures made under an older draft may have to be made again |
| Upstream declines or ignores the proposal | Nothing here depends on acceptance: the project stands as an out-of-tree reference. The small fixes are still offered; no second issue is opened on the library and the matter is not pressed |
| Upstream ships its own ML-DSA support first and this work becomes redundant | That would meet the aim, which is to help the community and get this capability upstream. Sigstore's Python client is reported to plan verification of unlogged-key bundles of version 2 [R-SIGSTORE-PY-1966]; when upstream code exists it replaces ours behind the same port, and the policy, tests and evidence remain |
| The two signature files are separable | The default policy requires both and `verify` names the missing one; a stock upstream verifier given only the traditional file still accepts it. Stated in the limitations and raised upstream |
| The library pin | Upstream's last release is over a year old, and part of what we call is private there. Everything upstream is confined to one package, and compatibility tests gate every move of the pin. A pin to a commit also limits publishing — public package indexes do not normally accept a dependency on a Git commit — which ADR 0006 records |
| Upstream's policy on AI assistance [R-SIGSTORE-AI-POLICY] | Anything bound upstream is in your own words, discloses the assistance, starts with an issue, stays under 1,000 lines per pull request and carries only your sign-off; this repository is not promoted there, and the AI-drafted proposal notes stay out of the public repository until you have posted your own text (section 9). The policy says a breach may mean immediate closure |
| The standing of an algorithm changes | Suites are data: the default can move by changing policy, not code; monthly review and named triggers ([algorithm status](assurance/algorithm-status.md)) |
| No independent review of this project or of the algorithm status review, and no published audit found of the ML-DSA code in the cryptographic library | Said plainly in the notice and the limitations; no claim otherwise; a human review is requested in the Evidence pack milestone |
| The repository uses SHA-256 object names, which some tools may not yet support | Checked on 2026-12-13 for what runs outside GitHub: Git and uv work with it, the commit checks are tested against repositories in both object formats, and gitleaks scanned this repository's history. The GitHub Actions the workflows use — checkout, CodeQL, dependency review — could not be tried from the session that wrote them; the first pull request is their test, and any that cannot work is reported to you |
