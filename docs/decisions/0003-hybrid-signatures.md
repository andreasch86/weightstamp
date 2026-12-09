---
status: accepted (owner's rulings of 2026-12-06 and 2026-12-09); the wording of this record awaits approval with the plan
date: 2026-12-09
decision-makers: project owner
consulted: —
informed: —
---

# 0003 — Hybrid signatures: two separate signatures, the default pairing and the composite experiment

## Context and problem statement

A hybrid pairs a post-quantum signature with a traditional one, against two
failures: a break of the traditional algorithm, and a flaw in the much
younger post-quantum algorithm or its implementations. It helps only if a
verifier insists on both. This record decides how the two signatures are
held together, which algorithms form the default, and what becomes of the
composite signature the first plan was built on.

Hard rules that bear on it (brief of 2026-12-09): (1) never implement
cryptographic primitives; (2) extend the OpenSSF model-signing library and
its format, create no new format, and where hybrid signatures do not fit,
document the gap and raise it upstream; (3) verification checks every
signature present, and algorithms are chosen by policy.

Upstream findings, from the
[upstream review](../upstream/review-2026-12-09.md) ("as relayed" marks a
discussion read through a summarising tool):

| Finding | Source |
|---|---|
| A bundle carries exactly one signature; any other number must be rejected. | [R-SIGSTORE-BUNDLE] |
| Sigstore considered hybrid ("sign twice") bundles and declined them, citing complexity and fallback attacks. It registers no hybrid or composite algorithm and keeps traditional and post-quantum algorithms apart in its clients and infrastructure. | [R-SIGSTORE-PQC], [R-SIGSTORE-REG], [R-SIGSTORE-PQC-BLOG] |
| Post-quantum signatures belong in bundle version 2, a draft still marked unstable. Sigstore's Go client refuses ML-DSA keys in today's bundle version. | [R-SIGSTORE-BUNDLE-V2]; review, section 4 |
| The transition is left to applications, which may for a time accept both kinds of signature. As relayed, the plan for Cosign suggests signing twice where both are wanted, one bundle per operation. | [R-SIGSTORE-PQC], [R-COSIGN-5269] |
| Upstream's open proposal for several signed claims per model would accept the first signed claim that verifies; no policy requiring all of them was found. | review, section 3, item 4 |
| The library's key method takes ECDSA P-256, P-384 and P-521 keys only — not Ed25519. | review, section 1; [R-OMS-REGISTRY] |
| RFC 10073, *Composite ML-DSA* (November 2026), defines one combined signature value. No maintained library usable from Python ships it as a single call: not `cryptography` 51.0.1; Bouncy Castle does in Java, and Tink in C++, Go and Java only. | [R-RFC10073], [R-PYCA], [R-BOUNCYCASTLE], [R-TINK] |

Algorithm standing ([status review](../assurance/algorithm-status.md) of
2026-12-05): no credible published break of ML-DSA's standardised parameter
sets was found, and NIST has said it remains confident in its post-quantum
standards [R-NIST-STMT]. Ed25519's standing is uncertain: Anthropic and
OpenAI confirmed undisclosed weaknesses in "some of the cryptography that
protects the internet", though not in NIST's post-quantum standards
[R-JOINT-STMT]; the NSA advisory, read only through quotation, is taken by
named cryptographers to point at 256-bit elliptic curves [R-NSA-ADVISORY],
[R-VALSORDA], [R-SCHNEIER]; and notes of Sigstore's clients group dated
2026-12-08 record the working assumption that ECDSA P-256 and Ed25519 are
weaker than thought (review, section 2). The Cryptography Incident Review
Group advises the highest security level an application can support
[R-CIRG-1].

## Decision drivers

* Hard rules 1–3, and rule 6: where a rule cannot be met, stop and ask.
* Both signatures must be required; removal, swapping and downgrade must
  each fail for a named reason.
* Stay inside upstream's direction: one signature per bundle, no hybrid
  inside a bundle.
* Prefer algorithms with no known break (the owner's instruction).
* The two private keys may be held separately: Google Cloud KMS has no
  hybrid key type [R-GCPKMS-ALG].
* Crypto-agility: the traditional member must be removable by policy alone.

## Considered options

* **A.** Two separate single-signature files over the same model, with a
  verifier policy under which all must verify.
* **B.** The RFC 10073 composite as the default, in an upstream-shaped bundle.
* **C.** Two signatures inside one envelope.
* **D.** ML-DSA only, and wait for upstream.

## Decision outcome

**Option A is the default** (owner's ruling, 2026-12-09). **The default
pairing is ML-DSA-87 with ECDSA P-384** (rulings of 2026-12-06 and
2026-12-09), amending the algorithms named in hard rule 2 (ML-DSA-65 and
Ed25519). **Option B is permitted only as a labelled experiment** (ruling of
2026-12-09), on the terms below.

By default `sign` writes a signature set of two files and `verify` requires
both. Each carries upstream's own statement and exactly one signature.

| Signature file | Algorithm | Format | Produced by |
|---|---|---|---|
| Traditional | ECDSA P-384 | today's upstream format, unchanged; upstream's default file name, `model.sig` | upstream's code (for a key held in a key service, see ADR 0007) |
| Post-quantum | ML-DSA-87 | Sigstore bundle version 2, unlogged-key layout (a key the signer manages, no transparency log; the certificate layout later), with the signing input exactly as upstream defines it; file name provisional | this project, behind a codec port (ADR 0006) |

Registered suites (the registry itself is ADR 0008):

| Suite | Signature set | Status |
|---|---|---|
| `mldsa87-ecdsa-p384` | both files above | `default` |
| `mldsa87` | the post-quantum file alone | `allowed` |
| one of upstream's ECDSA curves alone | the traditional file alone | `flagged`: only for reading models signed with stock upstream tools; in no default policy |
| RFC 10073 `id-MLDSA87-ECDSA-P384-SHA512` | one composite signature | `experimental` |

The brief's original pairing, ML-DSA-65 with Ed25519, is not registered:
Ed25519's standing is uncertain, and the upstream library neither signs nor
verifies with Ed25519 keys.

### Terms of the composite experiment

1. Its own module, `weightstamp.experimental`, off the default path.
2. Off unless explicitly enabled, for signing and verifying alike; with the
   switch off the tool neither writes nor accepts a composite signature.
3. Labelled experimental in help text, command output and documentation.
4. Library calls only: concatenation, one hash call, two signature calls.
5. Checked against the test vectors in the RFC's Appendix E.
6. Never proposed upstream, and excluded from anything offered there.
7. Deleted or replaced once a maintained library ships the scheme.
8. *Proposed; not covered by the ruling.* Its container is not an upstream
   format. No upstream bundle can carry a composite signature (option B
   below), so with the switch on the experiment writes a private file of
   its own, named and typed as experimental, which no upstream tool reads.
   The file is never described as a format, never read with the switch off
   and never offered upstream; its layout is recorded in ADR 0006. This
   touches hard rule 2, so it is put to the owner in the plan (section 5),
   with the alternative that the experiment writes no file at all.

### Rules of this record

| # | Rule | Meaning |
|---|---|---|
| 1 | Policy decides, not the file | The suite, the members it requires and the trusted key sets come from the verifier's policy and trust store. Nothing in a signature file, and no file's absence, lowers the requirement. |
| 2 | Every signature present is verified | Each member of the signature set is checked in full — shape, signature, then its manifest against the model on disk — and one failure rejects the model. The default policy also requires one traditional and one post-quantum signature, both valid. There is no "at least one" mode. |
| 3 | No default policy accepts a traditional signature alone | Reading a model signed with stock upstream tools takes an explicit, non-default policy, and `verify` and `inspect` then say that no post-quantum signature was required. |
| 4 | Fixed shapes | One signature per file; each algorithm only in its own bundle version (ECDSA in today's, ML-DSA in version 2); keys and signatures of a length that some algorithm known to the tool produces. Anything else is rejected before any cryptography runs. |
| 5 | Dedicated keys per suite | The key pairs of a key set are generated, trusted and retired as one unit and serve one suite; a key from a hybrid key set is never accepted on its own ([R-BSI-TR02102] §5.3.4). |
| 6 | Pure, hedged ML-DSA only | Never the pre-hash variant [R-FIPS204]. The signing input is upstream's, never ours. |
| 7 | Nonces are never ours | The fresh secret value ECDSA needs for each signature comes from the library — by the deterministic method of [R-RFC6979] where this project's adapter makes the call, drawn by the library where upstream's signer makes it — or from the key service. |
| 8 | Verify before release | A signer checks every signature against its pinned public key and writes the set only when all have verified; it never leaves half a set behind. |
| 9 | Named suites | Each suite is a registry entry with a status and sunset dates (ADR 0008). Only algorithms with no known break in the dated status review may be in the default suite; a weakened or broken one is refused. |

### How each tamper case is rejected

The verifier holds the default policy; failure reasons are the closed
vocabulary of the [glossary](../glossary.md).

| Tamper case | Caught by | Failure reason |
|---|---|---|
| A file of the model changed, added or removed | comparing each member's manifest with the model on disk | *artefact changed*, *artefact unexpected*, *artefact missing* |
| Signature swapped: a value made over other content or with another key | the signature check under the trust anchor | *signature invalid* |
| Signature file swapped for one from another model | its signature verifies; its manifest does not match this model | *artefact changed* (or *missing*, *unexpected*) |
| One of the two files removed (the missing half) | the suite requires a member that is absent | *signature missing* |
| Signature made under a weaker suite: a smaller parameter set, or a traditional signature by a key trusted only for a flagged suite | the suite is not one the policy accepts (bundle version 2 names no algorithm, so a smaller parameter set is recognised by the length of its signature) | *suite not permitted* |
| Envelope carrying more than one signature | the shape check | *bundle malformed* |
| ML-DSA signature presented in today's bundle version | the shape check: wrong bundle version for the algorithm | *bundle malformed* |
| Signature by a key that is not a trust anchor | the trust store | *key not trusted* |

The unlogged-key layout of bundle version 2 names no key, so there the
verifier tries the trust anchors its policy allows, and an untrusted key
surfaces as *signature invalid*.

### Consequences

* Good: no combiner on the default path. Each signature is an ordinary
  library signature, so hard rule 1 is met as written. The project owns the
  routing, the all-must-verify policy and the code that reads and writes
  the post-quantum file, including bundle version 2's signing input: a
  prefix and a double SHA-256 built from library calls, which no Sigstore
  client was found to implement yet and for which no published vectors
  exist.
* Good: no new format. The traditional file is upstream's own, so stock
  upstream tools should verify a weightstamp-signed model today; a
  compatibility test will show it.
* Good: all-must-verify is designed to align with NIST IR 8547 §3.2.2 on
  dual signatures and with ETSI TS 119 312, which requires both signatures
  of a hybrid to be valid [R-IR8547], [R-ETSI-119312]. Neither body has
  reviewed or endorsed this project.
* Bad: **the two files are separable.** Delete one and the other still
  verifies on its own. Nothing cryptographic ties them together: the
  protection is the verifier's policy requiring both, and it protects only
  verifiers that apply it [R-RFC9955].
* Bad: **a stock upstream verifier given only the traditional file accepts
  it**, unaware that a post-quantum signature was expected. For users of
  stock tools the model is protected by ECDSA P-384 alone.
* Bad: **the post-quantum file follows an unstable upstream draft**, and no
  stock tool verifies it yet: no Sigstore client implements the unlogged
  signature of version 2 (review, section 3, item 3). The draft fixes no
  ML-DSA parameter set or context string for that layout, and Sigstore's
  logged path accepts ML-DSA-44 only. A file made against one revision of
  the draft may not verify after the next.
* Bad: ML-DSA-87 adds margin against advances in lattice attacks; it does
  not lift the cap that SHA-256 sets inside upstream's formats (ADR 0005).
* Bad: every hybrid is **outside CNSA 2.0**, which names ML-DSA-87 without
  a hybrid [R-CNSA2-PKIX]. The `mldsa87` suite uses the parameter set it
  names: alignment of one algorithm choice, never a claim of compliance.
  The hash function and CNSA 2.0's other requirements are outside it.
* Bad: the experiment is security-critical glue that the project owns. RFC
  10073 is written for X.509; it permits raw use elsewhere (§5) but warns
  that such use needs its own analysis (§9.2), and a composite signature is
  not strongly unforgeable (§9.2.2).
* Neutral: Sigstore's design records that cryptographers advise against
  hybrid bundles for their complexity and fallback risk [R-SIGSTORE-PQC].
  Rules 1–3 are the answer: no default policy takes one signature as enough.
* Neutral: the hybrid is interim by design. All traditional signature
  algorithms are deprecated after 2030 under NIST IR 8547 [R-IR8547];
  retiring the traditional member means no longer writing one file.

**The gap to raise upstream.** Upstream defines neither a verification
policy nor a file layout for a model that carries a traditional and a
post-quantum signature, and its multi-claim proposal would accept whichever
verifies first. Under hard rule 2 the gap is documented here and in ADR
0006 and raised as question 4 of the
draft proposal (delivered to the owner as a file; not published), which the owner rewrites
and posts personally. No hybrid or composite inside a bundle is proposed.

### Confirmation

* Every row of the tamper table is a named test that rejects for the reason
  shown. Property tests remove either file, or flip any single bit of a
  signature file, the statement or a trusted key; verification must fail.
* Compatibility tests: the stock upstream tool verifies the traditional file
  on its own (evidence of the benefit and of the separability limit alike);
  models signed by upstream verify only under the explicit non-default
  policy. A test fails if a default policy lists a `flagged` or
  `experimental` suite.
* The version 2 signing input is checked against vectors this project
  publishes until upstream has its own; the upstream-drift job (ADR 0001)
  reports any change to the draft. Known-answer tests for the component
  algorithms are listed in ADR 0002.
* Experiment: the RFC's Appendix E vectors pass; with the switch off `sign`
  cannot produce, and `verify` rejects, a composite signature; an
  `import-linter` contract lets only the composition root import
  `weightstamp.experimental`. (Tried informally on 2026-12-05 and
  2026-12-06: the RFC's vectors for this pairing verified using only public
  calls of `cryptography` 51.0.1. That is not yet test evidence.)

## Pros and cons of the options

| Option | Good | Bad |
|---|---|---|
| **A.** Two separate signature files (chosen) | The consequences above. | The consequences above. |
| **B.** RFC 10073 composite as the default | One signature value from a Standards Track RFC with test vectors. The pairing's name is signed over, so a half lifted out of a composite is not an ordinary signature of the model — the property option A lacks. | No maintained Python library ships the combiner, so the project would own security-critical glue on the default path (hard rule 1). No upstream format can carry it, so it would be a new format in all but name (hard rule 2), and stock tools could verify no part of it. |
| **C.** Two signatures inside one envelope | One file; DSSE itself allows several signatures. | Breaks upstream's exactly-one rule [R-SIGSTORE-BUNDLE]. The upstream library reads the first signature and does not check the count (review, section 1), so a stock verifier would silently ignore the second; a fix for that check is among the small fixes to be offered upstream. Still separable, and it puts ML-DSA in today's bundle version. |
| **D.** ML-DSA only, and wait | Simplest; matches Sigstore's direction and the parameter set CNSA 2.0 names; NCSC treats hybrids as an interim step [R-NCSC-NEXT]. Kept as the allowed suite `mldsa87`: moving to it means dropping one file. | No second check against a flaw in ML-DSA or its implementations, and nothing a stock upstream tool can verify today. |

## More information

* For ADR 0006: file names and layout, including the experiment's private
  file if the owner approves term 8; the ML-DSA context string and the
  parameter sets permitted in bundle version 2; the certificate layout, for
  which the draft requires timestamps.
* Planned next: a hash-based second post-quantum family (SLH-DSA) once the
  chosen library supports it [R-CIRG-1].
* Re-evaluate when upstream releases bundle version 2, settles the
  multi-claim layout or specifies a verification policy; when a maintained
  Python library ships RFC 10073; on any trigger in the status review.
* Related: ADR 0002 (library), 0005 (hash function), 0006 (relationship to
  the upstream format), 0007 (key provider design), 0008 (crypto-agility).
