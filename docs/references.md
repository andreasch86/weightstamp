# References

Every standard, specification, guidance document, paper, vendor page and
upstream source that informed the design so far, with version, date and
link. Decision records cite these by tag. Unless marked otherwise, each
entry was opened and checked on 2026-12-05 or 2026-12-06; the entries under
"Upstream projects" were read on 2026-12-09. Entries added or read again
on 2026-12-13, when the pipeline was built, say so in their own row. Files
hosted on GitHub were read in their raw form or from a local clone.

Citing a document here means only that it informed the design. Nothing on
this page claims certification, validation, audit or compliance; the project
is *designed to align with* the standards it names, and third-party names
are used factually, without implying endorsement.

Entries marked ◇ could not be read directly: they were read through
quotation or summary by a named third party or, for discussions on GitHub,
through a tool that summarises pages. They are to be re-read at source
before anything quotes them. Entries marked † are preprints or drafts that
have not been peer reviewed or finally published.

## Algorithms and encodings

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-FIPS204 | NIST FIPS 204, *Module-Lattice-Based Digital Signature Standard* | 13 August 2024; errata list last updated 31 July 2026 | <https://csrc.nist.gov/pubs/fips/204/final> |
| R-FIPS186-5 | NIST FIPS 186-5, *Digital Signature Standard (DSS)* | 3 February 2023 | <https://csrc.nist.gov/pubs/fips/186-5/final> |
| R-RFC8032 | RFC 8032, *Edwards-Curve Digital Signature Algorithm (EdDSA)* | January 2017 | <https://www.rfc-editor.org/rfc/rfc8032> |
| R-RFC6979 | RFC 6979, *Deterministic Usage of the Digital Signature Algorithm (DSA) and Elliptic Curve Digital Signature Algorithm (ECDSA)* | August 2013 | <https://www.rfc-editor.org/rfc/rfc6979> |
| R-RFC9881 | RFC 9881, *Internet X.509 Public Key Infrastructure -- Algorithm Identifiers for the Module-Lattice-Based Digital Signature Algorithm (ML-DSA)* | October 2025 | <https://www.rfc-editor.org/rfc/rfc9881> |
| R-RFC10073 | RFC 10073, *Composite Module-Lattice-Based Digital Signature Algorithm (ML-DSA) for Use in X.509 Public Key Infrastructure* | November 2026, Standards Track | <https://www.rfc-editor.org/rfc/rfc10073> |
| R-RFC9794 | RFC 9794, *Terminology for Post-Quantum Traditional Hybrid Schemes* | June 2025, Informational | <https://www.rfc-editor.org/rfc/rfc9794> |
| R-RFC9955 | RFC 9955, *Hybrid Signature Spectrums* | July 2026, Informational | <https://www.rfc-editor.org/rfc/rfc9955> |
| R-JOSE-COMPOSITE † | IETF Internet-Draft `draft-ietf-jose-pq-composite-sigs-07` (RFC 10073 for JOSE and COSE) | 23 November 2026 | <https://datatracker.ietf.org/doc/draft-ietf-jose-pq-composite-sigs/> |
| R-SSH-COMPOSITE † | IETF Internet-Draft `draft-ietf-sshm-composite-sigs-01` (RFC 10073 for SSH) | 17 November 2026 | <https://datatracker.ietf.org/doc/draft-ietf-sshm-composite-sigs/> |
| R-SP800-208 | NIST SP 800-208, *Recommendation for Stateful Hash-Based Signature Schemes* | October 2020 | <https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-208.pdf> |
| R-ACVP-MLDSA | NIST ACVP-Server, ML-DSA sample vectors (key generation, signature generation, signature verification) | tag v1.1.0.44, commit `c719d09` | <https://github.com/usnistgov/ACVP-Server/tree/master/gen-val/json-files> |
| R-WYCHEPROOF | C2SP Wycheproof test vectors | commit `c0cfeee`, 29 November 2026 | <https://github.com/C2SP/wycheproof> |

## Signature format and provenance

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-OMS | OpenSSF Model Signing specification | v1.0 (undated in its repository; read 2026-12-05) | <https://github.com/ossf/model-signing-spec/blob/main/spec/v1.0.md> |
| R-SIGSTORE-BUNDLE | Sigstore bundle format (`sigstore_bundle.proto`) | bundle v0.3; protobuf-specs v0.5.2 | <https://github.com/sigstore/protobuf-specs/blob/main/protos/sigstore_bundle.proto> |
| R-SIGSTORE-REG | Sigstore algorithm registry | read 2026-12-05 | <https://github.com/sigstore/architecture-docs/blob/main/algorithm-registry.md> |
| R-SIGSTORE-PQC | Sigstore post-quantum design (the repository's read-only copy of a design document kept elsewhere) | copy of 12 October 2026, commit `82f7d95`; read 2026-12-05 and 2026-12-09 | <https://github.com/sigstore/architecture-docs/blob/main/pqc-design.md> |
| R-DSSE | Dead Simple Signing Envelope, protocol and envelope | read 2026-12-05 | <https://github.com/secure-systems-lab/dsse/blob/master/protocol.md> |
| R-INTOTO | in-toto Attestation Framework | v1.2 (Statement v1); read 2026-12-05 | <https://github.com/in-toto/attestation/tree/main/spec> |
| R-SLSA | SLSA specification | v1.2, 24 November 2025 | <https://slsa.dev/spec/v1.2/> |
| R-CYCLONEDX | CycloneDX specification (software and cryptographic bills of materials) | 1.7, 21 October 2025 | <https://cyclonedx.org/specification/overview/> |

## Upstream projects

The library and specification this project extends, Sigstore's plans and
draft format, the upstream discussions the
[upstream review](upstream/review-2026-12-09.md) relied on, and the two
contribution documents. Citing them implies no affiliation: `weightstamp`
is an independent project, and none of these projects has reviewed or
endorsed it.

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-MT | The OpenSSF model-signing library (package `model-signing`, repository `sigstore/model-transparency`) | release 1.1.1, 10 October 2025; main branch read at commit `88b6c8f`, 9 December 2026 | <https://pypi.org/project/model-signing/> · <https://github.com/sigstore/model-transparency> |
| R-MT-595 ◇ | `sigstore/model-transparency` issue #595, on support for ML-DSA signing and verification of models | opened 29 December 2025; open on 9 December 2026 | <https://github.com/sigstore/model-transparency/issues/595> |
| R-MT-596 ◇ | `sigstore/model-transparency` pull request #596, *Add ML-DSA Signing Implementation* (its branch was read directly; its discussion was not) | closed unmerged 22 January 2026 | <https://github.com/sigstore/model-transparency/pull/596> |
| R-MT-CONTRIB | `sigstore/model-transparency`, `CONTRIBUTING.md` and pull-request template | commit `88b6c8f`, 9 December 2026; `CONTRIBUTING.md` read again at commit `1ca2b4b`, 13 December 2026 | <https://github.com/sigstore/model-transparency/blob/main/CONTRIBUTING.md> |
| R-OMS-REGISTRY | `ossf/model-signing-spec`, `algorithm-registry.md` | commit `91bf841`, 18 September 2026 | <https://github.com/ossf/model-signing-spec/blob/main/algorithm-registry.md> |
| R-OMS-CONFORMANCE | `ossf/model-signing-spec`, conformance suite (`conformance/`) | commit `91bf841`, 18 September 2026 | <https://github.com/ossf/model-signing-spec/tree/main/conformance> |
| R-SIGSTORE-PQC-BLOG | Sigstore blog, *Post-Quantum Cryptography for Sigstore* | 2 October 2026 | <https://blog.sigstore.dev/pqc-sigstore/> |
| R-SIGSTORE-BUNDLE-V2 † | Sigstore bundle version 2 (`protos/sigstore_bundle_v2.proto` in `sigstore/protobuf-specs`) | unreleased draft, marked unstable; last changed in commit `755809c`, 3 December 2026 | <https://github.com/sigstore/protobuf-specs/blob/main/protos/sigstore_bundle_v2.proto> |
| R-SIGSTORE-AI-POLICY | Sigstore, policy on AI assistance in contributions (`AI_POLICY.md` in `sigstore/.github`) | undated; read 2026-12-09, and again at commit `bfd8b21` on 2026-12-13 | <https://github.com/sigstore/.github/blob/main/AI_POLICY.md> |
| R-SIGSTORE-PY-1966 ◇ | `sigstore/sigstore-python` issue #1966, *Sigstore v2 (PQC) Support in sigstore-python* | opened 5 November 2026; open on 9 December 2026 | <https://github.com/sigstore/sigstore-python/issues/1966> |
| R-COSIGN-5269 ◇ | `sigstore/cosign` issue #5269, *ML-DSA support* | opened 30 November 2026; open on 9 December 2026 | <https://github.com/sigstore/cosign/issues/5269> |
| R-DCO | Developer Certificate of Origin | version 1.1 (copyright 2004, 2006); read again 2026-12-13 | <https://developercertificate.org/> |
| R-COVENANT | Contributor Covenant (code of conduct) | version 3.0, offered under CC BY-SA 4.0; adopted by link in ADR 0010; read 2026-12-13 | <https://www.contributor-covenant.org/version/3/0/code_of_conduct/> |

## Transition guidance and policy

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-IR8547 | NIST IR 8547, *Transition to Post-Quantum Cryptography Standards* | final, October 2026 | <https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf> |
| R-CSWP39 | NIST CSWP 39 Update 1, *Considerations for Achieving Crypto Agility: Strategies and Practices* | 19 December 2025, updated 29 June 2026 (supersedes the December 2025 edition) | <https://csrc.nist.gov/pubs/cswp/39/upd1/considerations-for-achieving-crypto-agility/final> |
| R-NCSC-TIMELINES | UK NCSC, *Timelines for migration to post-quantum cryptography* | v1.0, 20 March 2025 | <https://www.ncsc.gov.uk/guidance/pqc-migration-timelines> |
| R-NCSC-NEXT | UK NCSC, *Next steps in preparing for post-quantum cryptography* | v2.0, 14 August 2024 | <https://www.ncsc.gov.uk/whitepaper/next-steps-preparing-for-post-quantum-cryptography> |
| R-BSI-TR02102 | BSI TR-02102-1, *Cryptographic Mechanisms: Recommendations and Key Lengths* | version 2026-01, 23 January 2026 | <https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TG02102/BSI-TR-02102-1.pdf?__blob=publicationFile> |
| R-ETSI-119312 | ETSI TS 119 312, *Electronic Signatures and Trust Infrastructures (ESI); Cryptographic Suites* | V2.1.1, June 2026 | <https://www.etsi.org/deliver/etsi_ts/119300_119399/119312/02.01.01_60/ts_119312v020101p.pdf> |
| R-CNSA2-PKIX † | NSA-authored Internet-Draft `draft-jenkins-cnsa2-pkix-profile-08` (CNSA Suite 2.0 profile) | 2 December 2026 | <https://datatracker.ietf.org/doc/draft-jenkins-cnsa2-pkix-profile/> |
| R-CNSA2-FAQ ◇ | NSA, CNSA 2.0 and quantum computing FAQ | reported v2.2, October 2026 | publisher: <https://www.nsa.gov/> (could not be opened) |
| R-AIRMF | NIST AI 100-1, *Artificial Intelligence Risk Management Framework (AI RMF 1.0)* | 26 January 2023; under revision | <https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf> |
| R-AI600-1 | NIST AI 600-1, *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile* | July 2024 | <https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf> |

## Algorithm standing (see `assurance/algorithm-status.md`)

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-NIST-STMT | NIST, statement on the implications of recent research for cryptographic security | 3 December 2026 | <https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security> |
| R-JOINT-STMT | Anthropic and OpenAI, joint statement on recent advances in cryptography | 5 December 2026 | <https://www.anthropic.com/news/joint-statement-cryptography> |
| R-CIRG-1 | Cryptography Incident Review Group, statement 1 | 30 November 2026 | <https://cirg.org/statements/1/> |
| R-NCSC-STMT | UK NCSC, statement on recent post-quantum cryptography research | 1 December 2026 | <https://www.ncsc.gov.uk/news/ncsc-statement-on-recent-post-quantum-cryptography-research> |
| R-CRYSTALS-STMT | CRYSTALS team, message to the NIST pqc-forum on the Anthropic lattice papers | 1 December 2026 | <https://groups.google.com/a/list.nist.gov/g/pqc-forum/c/No-cfdfij_M> |
| R-ANTHROPIC-LATTICE † | Anthropic, lattice papers (quasi-polynomial quantum algorithms for Module-LWE) | 30 November 2026 | <https://github.com/anthropics/formal-math/tree/main/lattices> |
| R-EPRINT-2026-3153 † | Follow-up tightening the running time of the algorithm in R-ANTHROPIC-LATTICE (abstract read) | 4 December 2026 | <https://eprint.iacr.org/2026/3153> |
| R-EPRINT-2026-2386 † | Gao, Han and Hu, sub-exponential classical algorithms for structured-lattice parameter families (prepared with OpenAI models, per its disclosure) | 8 October 2026 | <https://eprint.iacr.org/2026/2386> |
| R-ARXIV-2605-17412 † | Luo, claimed polynomial-time quantum attack on lattice schemes (unreviewed; not accepted) | May 2026 | <https://arxiv.org/abs/2605.17412> |
| R-EPRINT-2026-1591 † | Simon, claimed dihedral-coset quantum algorithm (disputed; not accepted) | 2026 | <https://eprint.iacr.org/2026/1591> |
| R-ANTHROPIC-HAWK | Anthropic, *Discovering cryptographic weaknesses* (HAWK; also reduced-round results on hash functions and ciphers) | 28 July 2026 | <https://www.anthropic.com/research/discovering-cryptographic-weaknesses> |
| R-PQCFORUM-HAWK | NIST pqc-forum, HAWK attack thread, including the designers' withdrawal and the second, unreviewed attack | 28–29 July 2026 | <https://groups.google.com/a/list.nist.gov/g/pqc-forum/c/2r2u6SbHun4> |
| R-NIST-ONRAMP | NIST, additional digital signature schemes, round 3 | read 2026-12-05 | <https://csrc.nist.gov/projects/pqc-dig-sig/round-3-additional-signatures> |
| R-EPRINT-2026-2181 † | Merz and Ran, attack on multivariate candidates (UOV, MAYO, SNOVA, QR-UOV) (abstract read) | November 2026 | <https://eprint.iacr.org/2026/2181> |
| R-EPRINT-2026-1486 † | Wesolowski, heuristic algorithm for the supersingular isogeny problem (abstract read) | July 2026 | <https://eprint.iacr.org/2026/1486> |
| R-EPRINT-2026-2635 † | Strenzke, security loss of SHA-256 parameter sets of LMS and XMSS (abstract read) | November 2026 | <https://eprint.iacr.org/2026/2635> |
| R-CVE-2026-41990 | Libgcrypt ML-DSA signing, missing bounds check | published 23 April 2026 | <https://nvd.nist.gov/vuln/detail/CVE-2026-41990> |
| R-CVE-2026-5194 | wolfSSL ECDSA certificate verification, missing digest-size checks | published 9 April 2026 | <https://nvd.nist.gov/vuln/detail/CVE-2026-5194> |
| R-NSA-ADVISORY ◇ | NSA advisory urging acceleration of post-quantum migration | 2 December 2026; read via R-VALSORDA and R-SCHNEIER | publisher: <https://www.nsa.gov/> (could not be opened) |
| R-VALSORDA | F. Valsorda, reading of the NSA advisory | 2 December 2026 | <https://words.filippo.io/nsa-advisory/> |
| R-SCHNEIER | B. Schneier, *NSA Urging Transition to Post-Quantum Cryptography* | 3 December 2026 | <https://www.schneier.com/blog/archives/2026/12/nsa-urging-transition-to-post-quantum-cryptography.html> |
| R-CHROME-P256 | Google Chrome Security Team, *Keeping HTTPS connections safe in Chrome* | 3 December 2026 | <https://blog.google/security/keeping-https-connections-safe-in-chrome/> |
| R-BERNSTEIN-MLDSA † | D. J. Bernstein, *Exploiting ML-DSA bugs* (abstract read) | 1 June 2026 | <https://cr.yp.to/papers/mldsa-20260601.pdf> |

## Libraries and key services

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-PYCA | `cryptography` (Python Cryptographic Authority), ML-DSA documentation and changelog | 51.0.1, 3 December 2026 | <https://cryptography.io/en/latest/hazmat/primitives/asymmetric/mldsa/> |
| R-PYCA-OPENSSL | `cryptography`, *The State of OpenSSL for pyca/cryptography* | 14 January 2026 | <https://cryptography.io/en/latest/statements/state-of-openssl/> |
| R-PYCRYPTODOME | PyCryptodome changelog and package metadata | 4.7.0, 30 November 2026 | <https://github.com/Legrandin/pycryptodome/blob/master/Changelog.rst> |
| R-LIBOQS-PY | liboqs-python changes and liboqs README | 0.16.0.2, 28 October 2026 | <https://github.com/open-quantum-safe/liboqs-python/blob/main/CHANGES.md> |
| R-PQCRYPTO | `pqcrypto` README | 1.0.0, 15 August 2026 | <https://github.com/backbone-hq/pqcrypto> |
| R-WOLFCRYPT-PY | wolfcrypt-py changelog and package metadata | 5.9.2.post0, 16 July 2026 | <https://github.com/wolfSSL/wolfcrypt-py/blob/master/ChangeLog.rst> |
| R-TINK | Tink (Python package; composite ML-DSA in the C++, Go and Java editions) | tink-py 1.16.1, 13 August 2026 | <https://pypi.org/project/tink/> |
| R-DILITHIUM-PY | `dilithium-py` README | 1.5.1, 13 October 2026 | <https://github.com/GiacomoPope/dilithium-py> |
| R-MLDSA-PY | `mldsa` (pure-Python ML-DSA verifier) README | 1.0.1, 26 July 2026 | <https://github.com/FiloSottile/mldsa-py> |
| R-BOUNCYCASTLE | Bouncy Castle (Java) release notes | 1.87, 11 November 2026 | <https://github.com/bcgit/bc-java/blob/r1rv87/docs/releasenotes.md> |
| R-GCPKMS-ALG | Google Cloud KMS, key purposes and algorithms | page updated 3 December 2026 | <https://cloud.google.com/kms/docs/algorithms> |
| R-GCPKMS-SIGN | Google Cloud KMS, `asymmetricSign` reference | read 2026-12-05 | <https://cloud.google.com/kms/docs/reference/rest/v1/projects.locations.keyRings.cryptoKeys.cryptoKeyVersions/asymmetricSign> |
| R-GCPKMS-REL | Google Cloud KMS release notes (post-quantum signing generally available) | entry of 16 July 2026 | <https://cloud.google.com/kms/docs/release-notes> |
| R-AWSKMS-SIGN | AWS KMS, `Sign` reference | read 2026-12-05 | <https://docs.aws.amazon.com/kms/latest/APIReference/API_Sign.html> |
| R-AWSKMS-MLDSA | AWS KMS developer guide, ML-DSA keys | read 2026-12-05 | <https://docs.aws.amazon.com/kms/latest/developerguide/mldsa.html> |
| R-AZURE-KEYS | Azure Key Vault, key types and algorithms | page dated 17 November 2026 | <https://learn.microsoft.com/en-us/azure/key-vault/keys/about-keys> |
| R-VAULT-TRANSIT | HashiCorp Vault, transit secrets engine reference | v2.x; read 2026-12-05 | <https://github.com/hashicorp/web-unified-docs/blob/main/content/vault/v2.x/content/api-docs/secret/transit.mdx> |
| R-PKCS11-32 | OASIS, *PKCS #11 Specification Version 3.2* | OASIS Standard, 3 June 2026 | <https://docs.oasis-open.org/pkcs11/pkcs11-spec/v3.2/os/pkcs11-spec-v3.2-os.html> |

## Tooling and platform

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-UV | uv documentation (lockfile, build backend, preview features) | uv 0.13.13, 4 December 2026 | <https://docs.astral.sh/uv/> |
| R-RUFF | Ruff versioning policy and rules | 0.17.6, 19 November 2026 | <https://docs.astral.sh/ruff/versioning/> |
| R-MYPY | mypy command-line reference (`--strict`) | 2.4.1, 28 October 2026 | <https://mypy.readthedocs.io/en/stable/command_line.html> |
| R-TY | ty changelog | 1.0.0, 1 December 2026 | <https://github.com/astral-sh/ty/blob/main/CHANGELOG.md> |
| R-IMPORT-LINTER | import-linter contract types and release notes | 2.17, 18 November 2026 | <https://import-linter.readthedocs.io/en/stable/> |
| R-COVERAGE | coverage.py configuration and exclusion reference | 7.18.0, 29 November 2026; both pages read again 2026-12-13 | <https://coverage.readthedocs.io/en/latest/config.html> · <https://coverage.readthedocs.io/en/latest/excluding.html> |
| R-PYTEST | pytest configuration reference | 9.2.0, 27 October 2026 | <https://docs.pytest.org/en/stable/reference/customize.html> |
| R-HYPOTHESIS | Hypothesis reference | 6.170.29, 5 December 2026 | <https://hypothesis.readthedocs.io/en/latest/reference/api.html> |
| R-TYPER | Typer release notes | 0.29.3, 25 November 2026 | <https://typer.tiangolo.com/release-notes/> |
| R-CYCLONEDX-PY | cyclonedx-bom usage | 9.0.2, 1 December 2026 | <https://cyclonedx-bom-tool.readthedocs.io/en/latest/usage.html> |
| R-CONVCOMMITS | Conventional Commits | 1.0.0 | <https://www.conventionalcommits.org/en/v1.0.0/> |
| R-PYTHON-VERSIONS | Python developer's guide, status of Python versions | read 2026-12-05 | <https://devguide.python.org/versions/> |
| R-GH-BRANCHES | GitHub Docs, about protected branches (plan availability) | read 2026-12-05 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches> |
| R-GH-RULESETS | GitHub Docs, about rulesets (plan availability) | read 2026-12-05 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets> |
| R-GH-CODESCAN | GitHub Docs, about code scanning (repository types; CodeQL licence) | read 2026-12-05 | <https://docs.github.com/en/code-security/concepts/code-scanning/code-scanning> |
| R-GH-DEPREVIEW | GitHub Docs, about dependency review | read 2026-12-05 | <https://docs.github.com/en/code-security/concepts/supply-chain-security/dependency-review> |
| R-GH-SECRETS | GitHub Docs, enabling secret scanning (repository types) | read 2026-12-05 | <https://docs.github.com/en/code-security/how-tos/secure-your-secrets/detect-secret-leaks/enable-secret-scanning> |
| R-GH-PAGES | GitHub Docs, what is GitHub Pages (plan availability) | read 2026-12-05 | <https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages> |
| R-GH-ATTEST | GitHub Docs, artefact attestations (plan availability) | read 2026-12-05 | <https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations> |
| R-GH-BILLING | GitHub Docs, billing for GitHub Actions | read 2026-12-05 | <https://docs.github.com/en/billing/concepts/product-billing/github-actions> |
| R-GH-PROJECTS | GitHub Docs, REST interface for Projects (token types accepted) | read 2026-12-05 | <https://docs.github.com/en/rest/projects> |
| R-GH-DEPENDABOT | GitHub Docs, Dependabot supported ecosystems | read 2026-12-05 | <https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories> |
| R-GH-ACTIONS-SEC | GitHub Docs, secure use reference for Actions (pinning) | read 2026-12-05 | <https://docs.github.com/en/actions/reference/security/secure-use> |
| R-GH-REQUIRED-CHECKS | GitHub Docs, troubleshooting required status checks (a job skipped by a condition reports success; `always()` with `needs`) | read 2026-12-13 | <https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks> |
| R-GH-MERGE | GitHub Docs, about merge methods on GitHub | read 2026-12-13 | <https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/about-merge-methods-on-github> |
| R-GH-SIGNOFF | GitHub Docs, managing the commit signoff policy for your repository | read 2026-12-13 | <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-the-commit-signoff-policy-for-your-repository> |
| R-GH-PVR | GitHub Docs, privately reporting a security vulnerability | read 2026-12-13 | <https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately> |
| R-GH-DEPENDABOT-OPTIONS | GitHub Docs, Dependabot options reference (`cooldown`, `commit-message`) | read 2026-12-13, in the page's source in `github/docs` | <https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference> |
| R-GH-RUNNERS | `actions/runner-images`, list of hosted runner images and their labels | read 2026-12-13 | <https://github.com/actions/runner-images> |
| R-ACTIONS-PINNED | The definitions and READMEs of the actions the workflows pin: `actions/checkout` v7.0.1, `astral-sh/setup-uv` v10.4.2, `github/codeql-action` v4.39.5, `actions/upload-artifact` v7.0.2, `actions/dependency-review-action` v5.0.1 | each read at its pinned commit, 2026-12-13 | <https://github.com/actions/checkout> · <https://github.com/astral-sh/setup-uv> · <https://github.com/github/codeql-action> · <https://github.com/actions/upload-artifact> · <https://github.com/actions/dependency-review-action> |
| R-ZIZMOR | zizmor documentation (audits) | zizmor 1.33.1, 22 November 2026; read 2026-12-13 | <https://docs.zizmor.sh/audits/> |
| R-GITLEAKS | gitleaks (secret scanner; MIT licence) | v8.30.1, commit `83d9cd6`, 12 March 2026; source read and built 2026-12-13 | <https://github.com/gitleaks/gitleaks> |
| R-GO-RELEASES | Go downloads: the list of releases with the SHA-256 of each file, and the release history with the support policy ("supported until there are two newer major releases") | go1.27.5, released 2026-12-08; both read 2026-12-13 | <https://go.dev/dl/?mode=json&include=all> · <https://go.dev/doc/devel/release> |
| R-GH-DISABLE-WORKFLOWS | GitHub Docs, disabling and enabling a workflow (a disabled workflow is not triggered; in a public repository, scheduled workflows are disabled after 60 days without activity) | read 2026-12-13 | <https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows> |
| R-REPOSTATUS | repostatus.org, project status badges (the "Concept" badge in the README) | read 2026-12-13; the badge address names the version "latest" | <https://www.repostatus.org/> |

## Licensing and attribution

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-SPDX | SPDX licence list | 3.29.0, 16 September 2026 | <https://spdx.org/licenses/> |
| R-MPL2 | Mozilla Public License | 2.0, January 2012 | <https://www.mozilla.org/en-US/MPL/2.0/> |
| R-APACHE2 | Apache License | 2.0, January 2004 | <https://www.apache.org/licenses/LICENSE-2.0> |
| R-CFF | Citation File Format | 1.2.0; read 2026-12-06; its schema used to check `CITATION.cff` on 2026-12-13 | <https://citation-file-format.github.io/> |
| R-MADR | Markdown Architectural Decision Records | 4.0.0, 17 September 2024 | <https://adr.github.io/madr/> |

## Design method

| Tag | Document | Version / date | Link |
|---|---|---|---|
| R-DDD | E. Evans, *Domain-Driven Design: Tackling Complexity in the Heart of Software* | Addison-Wesley, 2003 | book; ISBN 0-321-12521-5 |
| R-HEXAGONAL | A. Cockburn, *Hexagonal architecture* (ports and adapters) | 2005; read 2026-12-06 | <https://alistair.cockburn.us/hexagonal-architecture/> |

## To be added as later decision records are written

FIPS 180-4 and the other hash-function references (ADR 0005); the pinned
commit of the upstream library and upstream's discussion on carrying several
signed claims per model (ADR 0006, relationship to the upstream format);
NIST SP 800-57 (key management, ADR 0007); FIPS 205, the SLH-DSA standard
(ADR 0008); the source for the SOLID principles (with the component
diagrams in the "Sign and verify" milestone). What ADR 0010 (contribution
policy) relies on was added on 2026-12-13, under "Upstream projects" and
"Tooling and platform".
