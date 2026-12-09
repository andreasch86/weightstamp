# Limitations

**Status:** awaiting approval with the plan. First written 2026-12-06 and
amended 2026-12-09 for the new brief, before any code. It is kept current as
the project is built and finalised in the "Evidence pack" milestone. Hard
rule 4 applies: limitations are listed openly, never minimised.

Nothing has been built yet, so every entry below is a limitation of the
*design*. Limitations of the implementation will be added as they are found.

## What the project does not claim

* It is not certified, validated, audited or compliant under any scheme. It
  is *designed to align with* the standards named in `docs/references.md`.
* It is an independent project. It is not an OpenSSF or Sigstore project,
  and neither has reviewed or endorsed it.
* It has had **no independent security review**. It is written with an AI
  assistant; the owner reviews and merges every change, which is one
  person's review and not an independent one. The algorithm status review
  and the upstream review were also carried out by an AI assistant.
* No published independent audit was found of the ML-DSA code in the
  cryptographic library the project relies on (ADR 0002). No claim is made
  about the validation status of that library or anything it links.
* "No known break" is a dated statement about the public record
  (`algorithm-status.md`), not a statement that an algorithm is secure.

## What a valid signature does and does not show

* It shows that the holder of a trusted key signed exactly these files. It
  does **not** show that the model is safe, unbiased, free of back doors or
  fit for any purpose.
* Provenance fields are claims made by the signer. A valid signature shows
  the signer *made* the claim, not that it is *true*.
* The signing time is the signer's own statement unless a trusted timestamp
  is present. The first releases use neither a trusted timestamp nor a
  transparency log.
* The tool provides integrity and origin, not confidentiality. It does not
  encrypt anything.

## The two signatures

By default a model carries two signature files: a traditional one (ECDSA
P-384) and a post-quantum one (ML-DSA-87). See ADR 0003.

* **The two files are separable.** Nothing cryptographic ties them
  together. Delete one and the other still verifies on its own. The
  protection of having both exists only where the verifier's policy requires
  both, as this tool's default policy does.
* **A stock upstream verifier ignores the post-quantum file.** It reads the
  traditional file and accepts it, unaware that a second signature was
  expected. For users of stock upstream tools the model is protected by
  ECDSA P-384 alone.
* **The post-quantum file follows an unstable upstream draft.** Sigstore's
  bundle version 2 is unreleased, marked unstable, and changed as recently
  as 2026-12-03. No stock tool verifies this file today, and a file made
  against one revision of the draft may not verify after the next; such
  signatures may have to be made again. The path is labelled experimental.
* **The draft leaves details open.** It fixes no ML-DSA parameter set or
  context string for signatures that are not logged, and Sigstore's logged
  path accepts only ML-DSA-44. Our use of ML-DSA-87 there has not been
  confirmed by upstream.
* **No published test vectors exist for the draft's signing input.** Until
  upstream has some, the only vectors are ones this project produces.
* **The code for the post-quantum file is this project's own.** No upstream
  library was found that yet reads or writes an unlogged bundle of version
  2 or builds its signing input, so that code is ours, built from library
  calls, with no second implementation to check it against.
* **File names and layout are provisional.** Upstream has not settled how
  several signatures for one model are stored; ours will change to follow
  it (ADR 0006).
* **The traditional signature is interim.** All traditional signature
  algorithms are scheduled for deprecation, and the standing of 256-bit
  elliptic curves is uncertain. The second check is worth only as much as
  the traditional algorithm.

## Cryptographic design

* **Strength is capped by SHA-256 in upstream's formats.** The
  specification's root digest is always SHA-256, and bundle version 2 signs
  a double SHA-256 of the message. Both set collision strength below the
  level ML-DSA-87 is designed for. This project does not change upstream's
  formats on its own; the decision is ADR 0005 and awaits the owner's
  ruling, and the point is one to raise upstream.
* **Signing cannot be checked against NIST's signature-generation vectors.**
  The library signs only with fresh randomness, so those vectors cannot be
  reproduced byte for byte. Key-generation and verification vectors are run;
  signing is evidenced by round trips and by an independent verifier, which
  exercises verifiers rather than the signer. The independent verifier is a
  test-only package whose licence still needs the owner's ruling (ADR 0004);
  without it that check is not run.
* **The composite experiment is code the project owns.** The RFC 10073
  combiner exists only in the experiment: off unless explicitly enabled,
  never the default, never proposed upstream. No maintained Python library
  provides it, so its glue is ours. No upstream format can carry its
  signature, so with the switch on it would be kept in a private file of
  the project's own, a point that awaits the owner's approval (ADR 0003,
  term 8). RFC 10073 is written for X.509, and a composite signature is not
  strongly unforgeable: its bytes must never be used as an identifier.
* **Python cannot reliably erase secrets from memory.** Local private keys
  may linger in process memory.
* **Local key files are weakly protected.** The library's password
  protection for private-key files uses a fixed, low work factor. Local-file
  keys are for development and evaluation.

## Dependence on upstream

* **The upstream library's last release is over a year old** (1.1.1,
  October 2025), and that release imports two packages it does not declare.
  The project pins a known-good upstream commit or the next release
  (ADR 0006). A pin to a commit limits how this project itself can be
  published.
* **Upstream has no public extension point for signers.** Part of what this
  project calls is private upstream code, which can change without notice.
* **The runtime dependency set is large.** The upstream library brings
  Sigstore's Python client and its network stack: 34 distributions when
  resolved on 2026-12-09, six of them admitted only by named exception
  (ADR 0004).
* **Upstream may decline the proposal, or make this work redundant.** The
  project stands as an out-of-tree reference either way. If upstream ships
  its own ML-DSA support, upstream's code replaces ours.
* **The upstream review read discussions through a summarising tool.**
  Positions attributed to maintainers are "as relayed" until re-read at
  source; the Model Signing project's meeting notes were read only up to
  2026-11-18, and one further notes document, the chat channels and the
  mailing lists were not read (`docs/upstream/review-2026-12-09.md`).

## Standards and platforms

* A hybrid is outside CNSA 2.0, which names ML-DSA-87 without a hybrid, and
  so is SHA-256. The standards mapping will record alignment of one
  algorithm choice only.
* FIPS 204 has pending errata; the standards mapping tracks them.
* No wheels of the cryptographic library exist for Intel macOS or 32-bit
  Windows; those platforms are unsupported.

## Cloud keys

* Google Cloud KMS offers ML-DSA keys with software protection only, not in
  hardware modules.
* Cloud keys stay in this project and are not proposed upstream.
* Nothing has been tested against a live key service yet.

## Process

* Automated gates are not a substitute for human review of security-critical
  code, and the only human review planned is the owner's.
* The Projects board cannot be created or kept current from the assistant's
  session; it depends on steps the owner runs.
