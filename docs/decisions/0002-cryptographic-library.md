---
status: accepted (approved by the owner with the plan on 2026-12-13)
date: 2026-12-09
decision-makers: project owner
consulted: —
informed: —
---

# 0002 — Cryptographic library

## Context and problem statement

Hard rule 1 of the brief: never implement cryptographic primitives; use
maintained libraries only — the Python `cryptography` package, version 48 or
later, for ML-DSA (FIPS 204) — and verify current library and cloud support
in their documentation first. The brief therefore names the library. This
record is the verification the rule asks for: it confirms that the named
library can do what the design needs, records the version floor actually
needed, and keeps the comparison with the alternatives as evidence.

What the design needs (ADR 0003): ML-DSA-87 [R-FIPS204] and ECDSA P-384
[R-FIPS186-5], each used for a separate, ordinary signature; usable from
Python 3.12 on the platforms users run; permissively licensed; typed; and
able to work with keys held in a cloud key service (Google Cloud Key
Management Service first). The RFC 10073 composite is needed only by the
composite experiment.

Libraries and services were checked against primary documentation, and the
packages exercised in a throwaway Python 3.12 environment, on 2026-12-05;
upstream's use of the library was read on 2026-12-09. Sources are in
`docs/references.md`: [R-PYCA], [R-PYCA-OPENSSL], [R-RFC9881], [R-RFC10073],
[R-MT], and for the alternatives [R-PYCRYPTODOME], [R-LIBOQS-PY],
[R-PQCRYPTO], [R-WOLFCRYPT-PY], [R-TINK], [R-DILITHIUM-PY], [R-MLDSA-PY].

## Decision drivers

* Hard rule 1, as written.
* Maintained by an established team; security fixes arrive promptly.
* Final FIPS 204 ML-DSA (not round-3 Dilithium).
* Self-contained binary wheels for CPython 3.12 — no compiler, no system
  library, nothing downloaded at import time.
* The same library upstream uses, so that pieces can be offered upstream
  without a new dependency.
* Permissive licence (ADR 0004); type information shipped.
* Works with remote signers: can verify signatures made by a cloud key
  service.
* Honest position on audits: none may be claimed that does not exist.

## Considered options

| # | Library (version checked) | Outcome |
|---|---|---|
| 1 | **pyca/cryptography** 51.0.1 | **chosen** — the library hard rule 1 names |
| 2 | PyCryptodome 4.7.0 | not chosen |
| 3 | liboqs-python 0.16.0.2 (Open Quantum Safe) | rejected |
| 4 | pqcrypto 1.0.0 | rejected |
| 5 | wolfcrypt-py 5.9.2 | rejected |
| 6 | Tink (Python) 1.16.1 | rejected |
| 7 | dilithium-py 1.5.1 | rejected |
| 8 | `mldsa` 1.0.1 (verify-only, pure Python) | not chosen; candidate second-opinion verifier in tests, subject to a licence ruling |
| 9 | Calling the `openssl` command-line tool | rejected |

## Decision outcome

**Chosen: option 1, `cryptography` (Python Cryptographic Authority), as the
only cryptographic library this project calls.** It provides both algorithms
of the default suite, ML-DSA-87 and ECDSA P-384, which sign separately. The
upstream library, whose code makes the traditional signature, calls the same
package, and so does Sigstore's Python client [R-MT]. As relayed, the use of
a separate, educational ML-DSA library was among the reasons the earlier
upstream attempt was closed [R-MT-596].

**Version.** Hard rule 1 sets the floor at 48. We declare `>=51.0.1` and
lock the exact version, for the reasons in this table:

| Need | First version that meets it |
|---|---|
| ML-DSA in the official wheels — the floor in hard rule 1 | 48.0.0 (2026-05-04) |
| X.509 certificates with ML-DSA keys, for the certificate method (later) | 49.0.0 to sign and load; 50.0.0 to verify |
| External μ and the streaming μ hasher — the composite experiment with a remote key only | 49.0.0; 50.0.0 |
| The latest security fix in the changelog (CVE-2026-69247, in PKCS #7 decryption, which this project does not call) | 50.0.0 |
| Wheels for Windows on Arm (none were published for versions 48 to 50) | 51.0.0 |
| The version the design checks were run on | 51.0.1 |

The default key method needs nothing later than 48. The higher declared
floor is a choice: the library's maintainers give security support to
their latest release only, and, apart from a brief probe of ML-DSA signing
and certificates on 50.0.1 during the upstream review, we have tested
nothing older. Supporting an older version would mean testing it first.

The library is reached only through the project's own ports. The adapter
`weightstamp.crypto` (an anti-corruption layer) hides:

1. library types and exceptions — mapped to domain results and errors;
2. backend capability — availability of ML-DSA is probed at start-up, and
   the library version and linked backend are reported in diagnostics and
   recorded in the cryptographic bill of materials;
3. algorithm identity — the domain names algorithms; object identifiers and
   exact key and signature lengths live in the adapter, and inputs are
   length-checked before the library is called;
4. key encodings — SubjectPublicKeyInfo and seed-form PKCS #8 as in RFC 9881;
5. what is signed — the adapter signs the bytes it is given. On the default
   path those bytes are upstream's signing input (ADR 0006), never a
   construction of ours.

Hash functions are a separate decision (ADR 0005).

### What the chosen library does and does not give us

| Capability | Status in 51.0.1 |
|---|---|
| ML-DSA-44 / 65 / 87, final FIPS 204, context strings (≤ 255 bytes) | yes — in official wheels since 48.0.0 |
| ECDSA P-384 (with deterministic nonces [R-RFC6979]) | yes |
| Hedged (randomised) ML-DSA signing | yes — the only mode |
| Deterministic ML-DSA signing | **no** |
| HashML-DSA (pre-hash variant) | **no** — not needed; Sigstore's design and RFC 9881 use pure ML-DSA [R-SIGSTORE-PQC] |
| External-μ signing and verification; streaming μ hasher | yes — not used on the default path |
| RFC 9881 public keys, seed-form private keys and X.509 certificates | yes |
| Import of expanded-form ML-DSA private keys | **no** — seed form only |
| RFC 10073 composite ML-DSA signatures as a single call | **no** — in no maintained Python library today; this matters to the experiment only (ADR 0003) |
| SLH-DSA | **no** — relevant to future policies only |
| Wheels: Linux x86-64/aarch64 (glibc, musl), macOS arm64, Windows amd64/arm64 | yes |
| Wheels: Intel macOS, 32-bit Windows | **no** — dropped in 49.0.0 |
| Type information (`py.typed`) | yes |
| Licence | Apache-2.0 OR BSD-3-Clause |
| Published independent audit of the ML-DSA code path | **none found** |

### Consequences

* Good: one long-established library supplies both algorithms. It is already
  a dependency of the upstream library and of Sigstore's Python client, so
  we add no new dependency family, and a piece offered upstream brings none.
* Good: no combiner is needed on the default path. Each signature is one
  ordinary library call.
* Bad — **signing known-answer tests cannot be run through this library.**
  It signs only in hedged mode with internal randomness, so NIST's
  signature-*generation* vectors cannot be reproduced byte for byte. We will
  run the official key-generation and signature-*verification* vectors, use
  the generation vectors as additional verification cases, and evidence
  signing by round trips and by cross-verification with an independent
  implementation. This is recorded as a limitation. Cross-verification
  exercises verifiers, not the signer: a recent paper [R-BERNSTEIN-MLDSA]
  shows that small ML-DSA signing bugs can interoperate with correct
  verifiers and still leak the key. That residual risk is one reason for
  keeping a second, traditional signature (ADR 0003).
* Bad: the independent verifier for that cross-check (option 8) is outside
  the licence rule and needs the owner's ruling by name (ADR 0004). Without
  it the cross-check is not run.
* Bad: the library's maintainers give security support to the latest
  release only and release often (seven releases between June and December
  2026). We accept frequent, automated upgrades gated by the vector tests.
* Bad: they have said its wheels may move from OpenSSL to a fork and do not
  promise feature parity across backends [R-PYCA-OPENSSL]. The start-up
  probe and the vector tests are our guard; a backend change is a reviewed
  upgrade.
* Bad: Intel-macOS and 32-bit Windows users have no wheel. Listed as
  unsupported platforms.
* Bad: the library's password-protected PKCS #8 output uses a fixed, low
  iteration count for key derivation that callers cannot raise. The
  local-file key provider (ADR 0007) must not present that as strong
  protection.
* Neutral: the traditional signature is made by upstream's code calling this
  library in upstream's own way; this project does not alter that call.
* Neutral: these are "hazardous materials" interfaces by the library's own
  naming; all use is confined to one adapter package.

### Confirmation

* `import-linter` contract: only `weightstamp.crypto` may import
  `cryptography`. The composite experiment reaches the library through that
  adapter too.
* Known-answer tests: NIST ACVP ML-DSA key-generation and
  signature-verification vectors [R-ACVP-MLDSA]; RFC 9881 Appendix C keys
  and certificates [R-RFC9881]; Wycheproof vectors for ML-DSA and ECDSA
  P-384 [R-WYCHEPROOF]; RFC 6979 Appendix A.2.6 for deterministic ECDSA
  P-384 [R-RFC6979]. For the experiment only: RFC 10073 Appendix E
  [R-RFC10073].
* Cross-implementation test in CI, once the licence ruling allows it:
  ML-DSA-87 signatures made by the adapter verify under an independent
  verifier.
* A test fails if the installed `cryptography` is older than the declared
  floor or lacks ML-DSA.
* The cryptographic bill of materials lists library, version and backend.

## Pros and cons of the other options

| Option | Good | Bad |
|---|---|---|
| 2. PyCryptodome 4.7.0 | Independent implementation (built on mldsa-native, no OpenSSL); deterministic mode, HashML-DSA, SLH-DSA; wheels for Intel macOS; in testing it interoperated with option 1 for keys, signatures and μ. | Its ML-DSA support is under two months old (4.1.0, 2026-10-19), with nine releases of the 4.x line in under seven weeks and one breaking interface change already; single listed author; no audit found. Its licence expression is `BSD-2-Clause AND Unlicense AND MIT`: `Unlicense` is outside the licence rule and the package is not a named exception (ADR 0004), so even test-only use would need the owner's ruling. |
| 3. liboqs-python 0.16.0.2 | — | Its maintainers state it should not be relied on in production; the package ships no binary and builds the C library at first import; two security advisories in September–October 2026, one permitting ML-DSA signature forgery in the wrapper. |
| 4. pqcrypto 1.0.0 | — | Wraps the vendor's own new Rust crates, self-described as not formally audited; beta status; no type information. |
| 5. wolfcrypt-py 5.9.2 | — | GPL-3.0-or-later or commercial, outside ADR 0004; source distribution only. |
| 6. Tink 1.16.1 | Maintained by Google; ML-DSA present. | No context-string parameter; imposes its own keyset format and signature prefix, which conflicts with upstream's bundle formats and with cloud key services' raw outputs. |
| 7. dilithium-py 1.5.1 | — | Its author forbids cryptographic use (educational, not constant time). |
| 8. `mldsa` 1.0.1 | Small, typed, dependency-free verifier by a well-known cryptography engineer. | Verification only, so it cannot be the primary library. Its licence is `CC0-1.0 OR 0BSD`; neither is within the licence rule since the ruling of 2026-12-09, so it cannot be used, even in tests, until the owner admits it by name. |
| 9. `openssl` command line | — | Depends on the user's system OpenSSL being ≥ 3.5; key material passes through process arguments or temporary files; untyped; hard to test. |

## Cloud key services checked (2026-12-05)

Hard rule 1 also asks which cloud key services support ML-DSA. The port
design is ADR 0007; this is the record of what was found. On the default
path a key service signs upstream's signing input for bundle version 2,
which is short, and the draft fixes no context string for it
[R-SIGSTORE-BUNDLE-V2]. An ordinary ML-DSA key therefore suffices: no
external-μ key type and no hybrid key type is required.

| Service | ML-DSA support | Protection | Traditional key available | Notes |
|---|---|---|---|---|
| **Google Cloud KMS** (first target) [R-GCPKMS-ALG], [R-GCPKMS-SIGN], [R-GCPKMS-REL] | ML-DSA-44, -65, -87; generally available since 16 July 2026 | software keys only | ECDSA P-384 (can be hardware-protected) | Two separate keys serve the default suite. The signing call has no context-string field; if upstream later fixed a non-empty context string, or for the composite experiment, the separate external-μ key type would be needed. Keys are not rotated automatically |
| AWS KMS [R-AWSKMS-SIGN], [R-AWSKMS-MLDSA] | ML-DSA-44, -65, -87 | hardware modules, per the vendor's documentation | ECDSA P-384 | Whole-message signing is limited to 4,096 bytes; the signing input of bundle version 2 fits. External μ is a message type on the same key |
| Azure Key Vault and Managed HSM [R-AZURE-KEYS] | none in the generally available service; appears only in a preview interface description | — | ECDSA P-384 | Not usable today |
| HashiCorp Vault, transit engine [R-VAULT-TRANSIT] | ML-DSA-44, -65, -87 in the Enterprise edition only | software | ECDSA P-384 | Its own "hybrid" key type has an undocumented encoding |
| PKCS #11 v3.2 tokens [R-PKCS11-32] | mechanism defined in the standard (3 June 2026); depends on the token | hardware | depends on the token | Design reference only |

Nothing was tested against a live service; that is the "Cloud keys"
milestone. The Cloud KMS provider stays in this project and is not proposed
upstream. No statement here is a claim about any vendor's certification or
validation status.

## More information

* We make no claim that this library, or any module it links, is validated or
  certified under any scheme. FIPS 204 itself has pending errata (NIST
  planning note, 2026-07-31); the standards mapping tracks this.
* Re-evaluate when: upstream ships its own ML-DSA signer for the offline
  methods; a maintained Python library exposes RFC 10073 composite
  signatures (the experiment is then deleted or replaced, ADR 0003); the
  library's wheels change backend; SLH-DSA is needed by policy.
* Related: ADR 0003 (hybrid signatures), ADR 0004 (licences), ADR 0005 (hash
  function), ADR 0006 (relationship to the upstream format), ADR 0007 (key
  provider design), ADR 0008 (crypto-agility).
