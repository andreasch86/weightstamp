# Algorithm status review

**Review date:** 2026-12-05 · **Next review:** on any trigger below, at every
release, and at least monthly.
**Status:** awaiting approval with the plan. Amended on 2026-12-09 for the
new brief, without repeating the review: one entry (2026-12-08) was added,
and the policy actions now match the owner's rulings — the default is
ML-DSA-87 and ECDSA P-384 as two separate signatures (2026-12-06, confirmed
2026-12-09), and the RFC 10073 composite exists only as an experiment
(2026-12-09).

## Why this exists

The owner's instruction: *"check to use post-quantum algorithms that haven't
been solved by Anthropic and OpenAI"*.

How it is read here: use only algorithms that have not been broken or
materially weakened — by the AI systems of those two laboratories in
particular, and by anyone in general — and apply the same test to the
traditional half of a hybrid, not only to the post-quantum half.

What can and cannot be shown: the instruction cannot be met literally. Both
laboratories have said they hold undisclosed findings, so nobody outside
them can show what unreleased models have or have not solved. What this page
*can* record is narrower — what the public record showed on a stated date,
against which sources — together with what follows for the algorithm policy
(ADR 0003, ADR 0008).

## How to read it

Status values:

* **No known break** — no credible published break or weakening of the
  standardised parameter sets was found on the review date. It does not mean
  "proven secure"; no algorithm is.
* **Uncertain** — no published attack, so the test above is still met, but a
  credible undisclosed or unreviewed concern bears on the algorithm. It may
  stay registered only in a flagged, non-default suite.
* **Weakened** or **broken** — refused.

An absence of reported breaks is weaker evidence than it looks, because
laboratories do not routinely publish what they tried without success.

Four things are kept apart: (1) a break of the scheme or its standardised
parameters; (2) an attack on one implementation — a bug or a side channel;
(3) a break of a *different* scheme; (4) unreviewed or undisclosed claims.

Method: three separate searches (AI-laboratory publications; the standing of
ML-DSA and Ed25519; the standing of every alternative), followed by an
adversarial pass that tried to disprove the "no break" conclusions and could
not. Sources were opened on the review date; tags refer to
`docs/references.md`.

Wording we may use elsewhere, always dated: *"On 5 December 2026 we found no
credible published attack, by AI systems or anyone else, that breaks ML-DSA
or lowers the claimed security of its standardised parameter sets."* Wording
we never use: "AI-proof", "unbroken by AI", "quantum-proof".

## What changed in 2026

| Date | Event | Kind | Effect on us |
|---|---|---|---|
| 2026-07-28 | Anthropic's Claude Mythos Preview found a key-recovery attack on **HAWK**, a NIST additional-signatures candidate. Confirmed by HAWK's designers, who withdrew it the next day. A weaker second attack was posted as an unreviewed draft whose authors say it was produced by OpenAI's GPT-5.6; it had not been independently verified on the review date. [R-ANTHROPIC-HAWK], [R-PQCFORUM-HAWK] | scheme break — *different scheme* | None. HAWK was never a candidate for this project. It is on the refuse list. |
| 2026-10 | A preprint prepared with OpenAI models gives asymptotic classical algorithms for structured-lattice parameter families. Its authors state no reduction in the concrete security of the specified parameter sets. [R-EPRINT-2026-2386] | context, unreviewed | None today. Watch. |
| 2026-11-30 | Anthropic published an asymptotic **quantum** algorithm for Module-LWE (the problem family behind ML-KEM and ML-DSA), found by an internal Claude model. [R-ANTHROPIC-LATTICE] | context, unreviewed | No effect on standardised parameters: the independent Cryptography Incident Review Group (CIRG) calls its cost at those sizes "galactic"; the Module-SIS side of ML-DSA is not treated. CIRG expects improvements and advises the highest security level an application can support, hybrids on different mathematical foundations, and agility. [R-CIRG-1], [R-CRYSTALS-STMT] |
| 2026-12-01 | UK NCSC: the research "does not represent a threat" to ML-KEM or ML-DSA; advice unchanged; agility matters. [R-NCSC-STMT] | agency statement | Supports the current direction. |
| 2026-12-02 | US NSA advisory urging immediate acceleration of post-quantum migration, citing discoveries disclosed by frontier AI companies. As quoted, it tells operators to inventory algorithms outside CNSA 1.0 and 2.0 — by example "elliptic curves other than P-384 or P-521 … EdDSA" — and to verify "RSA 3K or P-384 as the base size for roots". [R-NSA-ADVISORY], read via [R-VALSORDA], [R-SCHNEIER] | agency statement, read through quotation | **Bears on Ed25519** — see below. |
| 2026-12-03 | NIST: "has assessed the recent research results reported by Anthropic and remains confident in the security of our post-quantum cryptography standards"; a revised, more aggressive deprecation timeline for quantum-vulnerable algorithms will follow. [R-NIST-STMT] | agency statement | ML-DSA stands. Traditional algorithms face a shorter life. |
| 2026-12-03 | Chrome will stop trusting certificate-authority keys on ECDSA P-256 from 2027-03-15. [R-CHROME-P256] | ecosystem | Signals lost confidence in 256-bit curves. |
| 2026-12-04 | A first follow-up preprint tightens the running time of Anthropic's algorithm. It states that the standardised parameter sets remain far outside the range where the algorithm applies. [R-EPRINT-2026-3153] | context, unreviewed (abstract read) | None today. Improvements are arriving as CIRG predicted; watch. |
| 2026-12-05 | **Joint Anthropic–OpenAI statement:** researchers at both, testing unreleased models, separately found mathematical weaknesses in "some of the cryptography that protects the internet". The findings "do not affect NIST's post-quantum standards". No algorithm, method or cost is disclosed. [R-JOINT-STMT] | undisclosed claim | **Bears on Ed25519** — see below. |
| 2026-12-08 | Notes of Sigstore's clients group record the working assumption that ECDSA P-256 and Ed25519 are weaker than thought, and preparations to move to P-384 as a stop-gap. The notes name no source for the assumption. (Meeting notes, read 2026-12-09 through the [upstream review](../upstream/review-2026-12-09.md), section 2.) | ecosystem | Consistent with P-384 as the traditional algorithm of the default suite. Nothing in the notes bears on ML-DSA. |

Two implementation bugs found by Claude models in 2026 — Libgcrypt ML-DSA
signing [R-CVE-2026-41990] and wolfSSL ECDSA certificate verification
[R-CVE-2026-5194] — are fixed and are in libraries this project does not use.

## Status by algorithm

| Algorithm | Role here | Status on review date | Policy action |
|---|---|---|---|
| **ML-DSA-87** (FIPS 204) | post-quantum component of the default suite | **No known break.** No AI-laboratory result is reported to lower the security of its standardised parameter sets: the 30 November Module-LWE algorithm concerns the underlying problem family but is asymptotic only, as NIST, NCSC, CIRG and the CRYSTALS team say explicitly. Largest margin of the three sets. Two unreviewed 2026 claims of polynomial-time quantum attacks on lattice schemes exist; neither is accepted by reviewers [R-ARXIV-2605-17412], [R-EPRINT-2026-1591]. | Allowed. The post-quantum signature of the default suite `mldsa87-ecdsa-p384` and of the allowed suite `mldsa87` (ADR 0003). Best fit for CIRG's "highest level you can support". |
| ML-DSA-65 (FIPS 204) | — | **No known break**, as above. | Allowed; not registered in any suite. |
| ML-DSA-44 (FIPS 204) | — | **No known break**, thinnest margin. | Not registered in any suite. (It is the only parameter set Sigstore's logged signing path accepts today; this project does no logged signing.) |
| **ECDSA P-384** | traditional component of the default suite | **No known break.** No published attack; named in the NSA advisory (as quoted) as a base size for roots, which Valsorda reads as a stopgap. Quantum-vulnerable like all elliptic curves. | Allowed. The traditional signature of the default suite `mldsa87-ecdsa-p384`, made as a separate signature in its own file. No default policy accepts it alone; alone it is read only under the flagged suite for models signed with stock upstream tools (ADR 0003). |
| **Ed25519** (RFC 8032) | traditional component in the brief's original default | **Uncertain.** No published attack. But the joint statement confirms undisclosed weaknesses in "some of the cryptography that protects the internet", excluding NIST's post-quantum standards; and the NSA advisory, as read by well-known cryptographers, points at 256-bit elliptic curves, which include Ed25519. Also deprecated after 2030 under NIST IR 8547 [R-IR8547], with a tighter timeline announced. | **Not registered in any suite** (owner's ruling on the default pairing, 2026-12-06, confirmed 2026-12-09; ADR 0003). The upstream library neither signs nor verifies with it. |
| ECDSA P-256 and P-521 | the other two curves the upstream library signs with | P-256: **Uncertain**, on the same evidence as Ed25519 — no published attack, but it is a 256-bit curve of the kind the NSA advisory (as quoted) and the Sigstore notes of 2026-12-08 point at, and Chrome will stop trusting certificate-authority keys on it [R-CHROME-P256]. P-521: **No known break**, on the same evidence as P-384. | Never used for signing here and in no default policy. Read only under the flagged suite for models signed with stock upstream tools (ADR 0003). |
| RSA-3072 | possible traditional component | **No known break**, on the same evidence as P-384. | Not registered; a possible alternative with larger keys. |
| SLH-DSA (FIPS 205) | future alternate on different mathematics | **No known break**; rests on hash functions, where reported AI results reach reduced-round variants only [R-ANTHROPIC-HAWK]. | Planned as a second post-quantum family once the chosen library supports it. |
| FN-DSA / Falcon (FIPS 206) | — | Standard not yet published; open questions raised on NIST's forum after the lattice papers. | Refused until final and assessed. |
| HAWK | — | **Broken** (AI-found, confirmed by its designers, withdrawn). | Refused. |
| MAYO, SNOVA, UOV, QR-UOV, SQIsign and other on-ramp candidates | — | Not standardised; several **weakened** by 2026 preprints [R-NIST-ONRAMP], [R-EPRINT-2026-2181], [R-EPRINT-2026-1486]. | Refused. |
| LMS / XMSS (SP 800-208) | — | Stateful; require hardware modules [R-SP800-208]; SHA-256 parameter sets **weakened** in the formal model by an unreviewed 2026 preprint [R-EPRINT-2026-2635]. | Out of scope. |

## What follows for the design

1. **ML-DSA carries the security argument.** The traditional signature is
   defence in depth against a flaw in ML-DSA or its implementation. It is
   not meant to stand alone: no default policy accepts it alone, although
   an explicit non-default policy and any stock upstream verifier do
   (ADR 0003).
2. **A verifier that requires both signatures is designed to be at least as
   hard to deceive as one that requires the ML-DSA signature alone**,
   provided both implementations are correct and the hash function that
   upstream's formats fix (SHA-256, ADR 0005) holds. It is not free: the
   two signatures are separate files, so the protection exists only where
   the verifier's policy requires both (ADR 0003). A weakened traditional
   algorithm is also a weaker hedge, which is why the owner chose ECDSA
   P-384 over Ed25519 for the default suite. The RFC 10073 composite, which
   binds the two signatures together, is kept only as an experiment.
3. **The suite is data.** Swapping or removing a component is a policy change
   with sunset dates, not a code change (ADR 0008).
4. **Allowed algorithms only, and a refuse list.** The suite registry can
   name only suites built from algorithms this page allows; the one
   exception is that an algorithm marked uncertain may appear in a flagged,
   non-default suite. The algorithms marked "Refused" above are on the
   refuse list and are rejected whatever a policy file or signature file
   says. A test fails if the registry names an algorithm in any other way.
5. **Implementations are the nearer risk.** Use maintained libraries at
   current versions; run the NIST and Wycheproof vectors on every build.

## Re-review triggers

* NIST publishes its revised deprecation timeline, or revises FIPS 204.
* Anthropic, OpenAI or a government discloses what the December findings
  affect.
* Any CIRG follow-up, or any improvement of the 30 November algorithm that
  approaches standardised lattice parameters.
* A security release of the cryptographic library or its backend.
* A new result on SLH-DSA or FN-DSA, or publication of FIPS 206.

A scheduled job opens a review issue every month, and the release job fails
if this page's review date is more than 31 days old (ADR 0001). The issue
is a reminder, and the review does not depend on it: GitHub switches a
scheduled workflow off when a public repository has seen no activity for 60
days, and the reminders then stop until someone presses "Enable workflow"
on the page of the workflow "Scheduled" under the Actions tab. The review
is due every month whether or not an issue says so.

## Limits of this review

* **It was carried out by an AI assistant (Anthropic's Claude) searching
  public sources.** It is a literature review, not a cryptographer's
  assessment, and its author is a product of one of the two laboratories the
  instruction names. An independent human review is advisable; asking for
  one is planned in the "Evidence pack" milestone.
* The amendment of 2026-12-09 did not repeat the searches. The entry of
  2026-12-08 comes from the upstream review, which read those meeting notes
  for another purpose.
* The December findings are undisclosed, so their scope cannot be checked by
  anyone outside the laboratories and governments involved. That Ed25519 is
  affected is inference by named experts, not confirmation.
* The NSA advisory and the CNSA 2.0 FAQ could not be opened directly; their
  wording is taken from consistent quotations by named third parties.
* Several preprints were read as abstracts only; entries marked † in
  `docs/references.md` are not peer reviewed.
* The adversarial pass received the search on alternatives only in part (its
  output was truncated). That search's later findings were not independently
  re-checked, although the pass ran its own searches on SLH-DSA, FN-DSA,
  LMS/XMSS and the on-ramp candidates.
