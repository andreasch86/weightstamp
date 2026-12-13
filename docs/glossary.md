# weightstamp glossary — the shared language

Status: **approved by the owner with the plan on 2026-12-13** · Amended 2026-12-09 for the new brief · Applies to code, tests, documentation, issues and commit messages.

One term, one meaning. If a word below appears in code it carries exactly this
meaning; if a concept is missing, add it here first. Terms follow British
spelling (*artefact*, *licence*, *serialisation*). Where a term comes from an
external standard the source is named so that we stay aligned with it rather
than inventing a rival meaning. Sources are listed in `docs/references.md`.
The word *context* on its own always means a bounded context.

**The formats are upstream's.** Model, manifest, statement, envelope, bundle
and signature file are defined by the OpenSSF model-signing specification and
by the Sigstore, DSSE and in-toto specifications it builds on. This project
reuses them and does not redefine them; where the wording below and an
upstream document differ, the upstream document governs.

## 1. Shared kernel (used by every bounded context)

| Term | Meaning | Source |
|---|---|---|
| **Artefact** | One file that forms part of a model: weights, configuration, tokeniser data, a training-data manifest, a model card. Identified by its path relative to the model root. | — |
| **Model** | The unit that is signed: a directory tree (or a single file) of artefacts, treated as one whole. Upstream's notion, reused unchanged. | OMS |
| **Model root** | The directory against which artefact paths are resolved. Paths are always relative, POSIX-style and normalised; nothing outside the root can be named. | — |
| **Digest** | The output of a hash function over an artefact's bytes, always carried together with the hash algorithm's name. A bare hex string is never a digest. | in-toto |
| **Manifest** | The complete, ordered list of (artefact path, digest) pairs for a model, computed by upstream's own hashing code. Two models are the same if and only if their manifests are equal. | OMS |
| **Root digest** | The single digest that upstream's specification computes over a manifest's digests and records as the statement's subject. Always SHA-256, whatever hash function the artefacts use. | OMS |
| **Subject** | The thing a statement is about: a name plus one or more digests. | in-toto |
| **Statement** | A typed document that binds one or more subjects to a predicate. The statement — not the raw files — is what gets signed. Ours is upstream's model-signing statement, built by upstream's code and never altered. | in-toto, OMS |
| **Predicate** | The typed claims a statement makes about its subjects (for example the manifest, or provenance). | in-toto |
| **Envelope** | In today's bundle version, the signed wrapper around a statement: payload, payload type and signatures. DSSE allows several signatures; Sigstore's bundle rule allows exactly one, and our verifier rejects any other number. Bundle version 2 has no envelope: it carries the payload and the signature directly. | DSSE, Sigstore |
| **Pre-authentication encoding (PAE)** | The exact byte string that DSSE derives from payload type and payload. In today's bundle version it is the signing input; in bundle version 2 the signing input is derived from it. | DSSE |
| **Signing input** | The exact bytes handed to a signature algorithm. Defined by upstream for each bundle version — in version 2, for a signature that is not logged, a fixed prefix followed by a double SHA-256 of the PAE — and never by this project. | Sigstore |
| **Bundle** | The self-describing document that carries one signature, the signed payload and the verification material needed to check it. Sigstore's format, reused and not redefined. Two versions are in play: **today's bundle version** (0.3), which the upstream library writes and reads and which carries the traditional signature; and **bundle version 2**, Sigstore's draft for post-quantum signatures, still marked unstable, which carries the ML-DSA signature in its *unlogged-key layout* (a key the signer manages, with no transparency log). An algorithm never appears in the other version. | Sigstore |
| **Signature file** | A bundle stored on disk next to (never inside) the model, holding exactly one signature. Upstream's default name is `model.sig`, which the traditional signature file keeps. | OMS |
| **Signature set** | The signature files that belong to one model; each is a *member*. The default design writes two members, one traditional and one post-quantum. Verification checks every member present, and the policy says which must be present. Naming and layout on disk are provisional until upstream settles how several signed claims for one model are stored (ADR 0006). | — |
| **Detached** | A signature file is separate from the artefacts; signing never modifies an artefact. | — |

## 2. Algorithm Policy context

| Term | Meaning | Source |
|---|---|---|
| **Algorithm** | A named digital-signature scheme with a fixed parameter set, e.g. `ML-DSA-87`, `ECDSA P-384`, `Ed25519`. | FIPS 204, FIPS 186-5, RFC 8032 |
| **Algorithm identifier** | The stable string naming an algorithm in policies and trust stores, and in a signature file where its format records one. Code never branches on a literal algorithm name outside the Algorithm Policy context. | — |
| **Post-quantum algorithm** | An algorithm believed to resist attack by a cryptographically relevant quantum computer (here: ML-DSA). | RFC 9794 |
| **Traditional algorithm** | An algorithm whose security rests on problems a quantum computer could solve (here: ECDSA). We say *traditional*, not *classical*. | RFC 9794 |
| **Component algorithm** | One of the algorithms a hybrid suite pairs. | RFC 9794 |
| **Algorithm suite** | A named set of one or more component algorithms that must **all** sign and **all** verify. The unit that policy selects. Example: `mldsa87-ecdsa-p384`. | — |
| **Hybrid suite** | A suite containing at least one post-quantum and at least one traditional component algorithm (a *PQ/T hybrid*). | RFC 9794 |
| **Policy** | The rules that (a) choose the suite used for signing and (b) list the suites a verifier will accept, each with its sunset dates. Data, not code. | — |
| **Suite registry** | The policy's list of named suites. A suite is *registered* when it has an entry; each entry carries a suite status and sunset dates. | — |
| **Suite status** | `default`, `allowed`, `flagged` or `experimental`. A flagged suite is never used for signing by this tool and is in no default policy; a verifier can accept it only under an explicit, non-default policy, and `verify` and `inspect` then warn — because the standing of one of its algorithms is uncertain, or because it has no post-quantum member. An `experimental` suite belongs to the composite experiment and is ignored unless that is explicitly enabled. The status `experimental` is narrower than the label *experimental* (section 7): the default suite's post-quantum signature file carries the label, but the suite's status is `default`. | — |
| **Default policy** | The policy shipped with the tool: sign with the default hybrid suite; when verifying, require one traditional and one post-quantum signature, both valid, and accept only suites the policy lists. It never accepts a traditional signature alone. | — |
| **Crypto-agility** | The ability to add, prefer, deprecate or remove an algorithm suite by changing policy and registering an adapter, without changing domain or application code. | NIST CSWP 39 Update 1 |
| **Signing sunset** | The date after which a suite is no longer used for new signatures. | — |
| **Verification sunset** | The date after which a suite is no longer accepted at all. "Sunset dates" means both. | — |
| **Review-by date** | The date by which the shipped policy must be re-checked against the algorithm status review; after it the tool warns. | — |
| **Algorithm status** | The dated record of an algorithm's standing: *no known break*; *uncertain* (no published attack, but a credible undisclosed or unreviewed concern); *weakened* (its claimed security has been materially lowered); or *broken*. Only algorithms with no known break may be in the default suite; an uncertain algorithm may stay registered only in a flagged, non-default suite; a weakened or broken algorithm is refused. | — |
| **Refuse list** | Algorithms that are never accepted, whatever a signature file or configuration says (for example withdrawn candidates). | — |
| **Downgrade** | Any attempt to make a verifier accept less than its policy requires: a weaker suite, or only one of the signatures a hybrid suite requires. Always a rejection. | — |

## 3. Key Management context

| Term | Meaning | Source |
|---|---|---|
| **Key pair** | A private key and its public key for exactly one algorithm. | — |
| **Private key** | Signing key material. It stays inside its key provider; the domain and application layers never see its bytes. | — |
| **Public key** | Verification key material, carried with its algorithm identifier. | — |
| **Key reference** | A URI that names a key without containing it, e.g. `file:keys/release.mldsa87.pem` or `gcpkms://projects/…/cryptoKeyVersions/1`. | — |
| **Key provider** | Anything that can hold private keys and sign on request: local files first, cloud key services later. Reached only through a port. | — |
| **Remote signer** | A key provider whose private key cannot be exported (a cloud key service or hardware module); it receives bytes and returns a signature. | — |
| **Key hint** | The key fingerprint that today's bundle version records beside a signature, used only to look up a trust anchor. A hint, never a proof. Bundle version 2's unlogged-key layout carries none. | OMS, Sigstore |
| **Key set** | The key pairs — one per component algorithm — that together satisfy an algorithm suite. A hybrid suite needs a hybrid key set, whose key pairs are generated, trusted and retired as one unit and are never used alone or in another suite. | — |
| **Trust anchor** | A public key or key set that a verifier has decided, out of band, to trust for a named suite. | — |
| **Trust store** | The verifier's collection of trust anchors. Material inside a signature file is never a trust anchor merely by being there. | — |
| **Anti-corruption layer** | The adapter code that translates another party's vocabulary (resource names, enumerations, error types) into ours, so that its concepts never leak inwards. Used around the upstream library, the cryptographic library and each key provider. | Evans, *Domain-Driven Design* |

## 4. Signing context

| Term | Meaning | Source |
|---|---|---|
| **Signer** | The person or system on whose authority a model is signed. The word also names the software component that produces a signature (`SuiteSigner`, upstream's signers, a remote signer); the party is meant unless a component is named. | — |
| **Signing request** | Everything needed to sign: model root, policy, key references, optional provenance inputs. | — |
| **Component signature** | One signature by one component algorithm and one key. In the default design it is an ordinary single signature in its own signature file, over the signing input upstream defines for that bundle version. | RFC 9794 |
| **Hybrid signature** | The pair of independent signatures a hybrid suite requires: two signature files over the same model. Valid only if every one verifies; no subset has any standing. | RFC 9794 |
| **Composite signature** *(experimental)* | The alternative to two separate signature files: a single signature value made by both component algorithms of a pairing, each signing a message that names the pairing. Exists only in the composite experiment; never the default. | RFC 10073 |
| **Combiner** *(experimental)* | The small piece of code that builds and checks a composite signature from library calls. It contains no mathematics of its own and lives only in the composite experiment. | RFC 10073 |
| **Composite experiment** | The optional mode that signs and verifies with a composite signature. Experimental, and in addition: in its own module, off unless explicitly enabled, in no default policy and never proposed upstream (ADR 0003). No upstream format can carry a composite signature, so it is not a member of a signature set; the private file proposed for it awaits the owner's approval (ADR 0003, term 8). | — |
| **Message representative (μ)** | The 64-byte value that FIPS 204 derives from public key, context string and message, and that ML-DSA actually signs. *External μ*: the caller computes μ and the key provider signs it. Not needed on the default path, whose signing input is already short. | FIPS 204 |
| **Hedged signing** | ML-DSA signing that mixes fresh randomness into each signature. The only mode used. | FIPS 204 |
| **Context string** | The optional byte string (at most 255 bytes) bound into an ML-DSA signature. On the default path its value is whatever upstream's format fixes; in a composite signature it carries the label naming the pairing. Never shortened to *context*, which here means a bounded context. | FIPS 204, RFC 10073 |
| **Stamp** *(verb)* | To produce the signature set for a model. Used in prose; the command is `sign`. | — |

## 5. Verification context

| Term | Meaning | Source |
|---|---|---|
| **Verifier** | The relying party checking a model before using it. The word also names the software component that checks a signature (`SuiteVerifier`, a stock upstream verifier, the independent verifier used in tests); the party is meant unless a component is named. | — |
| **Verification policy** | What the verifier demands: accepted suites — and so which members of a signature set must be present — trust anchors, and whether unlisted files are tolerated. Chosen by the verifier, never by a signature file. | — |
| **Verification result** | The outcome of verification: a verdict plus the findings that justify it. | — |
| **Verdict** | `verified` or `rejected`. There is no partial success. | — |
| **Finding** | One specific, named reason contributing to a verdict (see failure reasons). | — |
| **Failure reason** | One of the closed vocabulary in the table below. | — |
| **Tamper** | Any change to an artefact, the manifest, the statement, a signature file or the signature set after signing. | — |
| **Stripping** | Removing a member from a signature set (the "missing half" of a hybrid signature) or, in the composite experiment, a component from a composite signature. A form of downgrade. | RFC 9794 (context) |
| **Separability** | A signature file can be removed and the remaining one still verifies on its own. Two separate signature files are separable, which is why a hybrid suite protects only a verifier whose policy requires both. | RFC 9955 (context) |
| **Fail closed** | When anything is unknown, unparseable or unexpected, the verdict is `rejected`. | — |

Failure reasons — the closed vocabulary:

| Failure reason | Raised when |
|---|---|
| *artefact changed* | An artefact's digest differs from the manifest in a signature file. |
| *artefact missing* | The manifest lists an artefact that is not in the model. |
| *artefact unexpected* | The model holds an artefact the manifest does not list, and the policy does not tolerate unlisted files. |
| *signature invalid* | A signature in the set does not verify under the trust anchors the policy allows for it. |
| *signature missing* | A member of the signature set that the policy's suite requires is absent. |
| *suite not permitted* | The signature set was made under a suite, or with an algorithm, that the policy does not accept — including one past its verification sunset or on the refuse list. |
| *key not trusted* | The key or certificate a signature file identifies is not, and does not lead to, a trust anchor. |
| *bundle malformed* | A signature file cannot be parsed or has the wrong shape: an envelope with more than one signature (or none), an algorithm in the wrong bundle version, a key or signature whose length fits no algorithm known to the tool, an unsafe artefact path. |

## 6. Provenance context

| Term | Meaning | Source |
|---|---|---|
| **Provenance** | A verifiable record of where, when, how and from what a model was produced. | SLSA |
| **Provenance statement** | A statement whose predicate records provenance for the model. It is a second statement, separate from upstream's model-signing statement, whose predicate allows no extra fields (ADR 0012). | SLSA, in-toto |
| **Producer** | The party or system that created the model (trained, fine-tuned or converted it). | SLSA |
| **Material** | An input the model was derived from: base model, training-data manifest, training code revision. Recorded by name and digest. | SLSA (*resolved dependencies*) |
| **Training-data manifest** | An artefact listing the datasets used in training, each by identifier and digest. It is signed like any other artefact; we do not sign the datasets themselves. | — |
| **Claim** | A provenance field asserted by the signer. A valid signature shows the signer *made* the claim, not that the claim is *true*. Upstream's multi-claim proposal uses the word differently, for one signed bundle about a model; that sense is always written *signed claim*. | — |
| **Signing time** | The time the signer says the signature was made. An unauthenticated claim unless a trusted timestamp is present. | — |

## 7. Assurance vocabulary

| Term | Meaning |
|---|---|
| **Designed to align with** | The only phrase we use for our relationship to a standard. We never say *certified*, *validated*, *audited* or *compliant*. |
| **Compatible with** | The only phrase we use for our relationship to another project or product. It reports what a compatibility test shows and never implies endorsement. |
| **Experimental** | Liable to change or be withdrawn without notice, and labelled as such wherever it appears; nothing should depend on its format staying as it is. Applies to the post-quantum signature file, because it follows upstream's unstable draft of bundle version 2, and to the composite experiment. |
| **Known-answer test (KAT)** | A test that feeds an official published input to a library and compares against the published output. |
| **Tamper test** | A test that alters one thing after signing and asserts that verification is rejected for the right failure reason. |
| **Compatibility test** | A test of this project against upstream: upstream's own test cases and the specification's test suite run against our adapter; our traditional signature file verified by the stock upstream tool; models signed by upstream verified by ours. |
| **Decision record (ADR)** | A short document, in MADR format, recording one significant choice, its context and the options rejected. Written before the code it governs. |
| **Evidence pack** | The contents of `docs/`: architecture diagrams, decision records, references, the upstream review and the assurance folder (threat model, standards mapping, algorithm status review, bills of materials, test evidence, limitations), together with `SECURITY.md`. |
| **SBOM / CBOM** | Software / cryptographic bill of materials, in CycloneDX format. |
| **Limitation** | A known gap between what the tool does and what a reader might assume. Limitations are listed openly, never minimised. |

## 8. Upstream and contributions

| Term | Meaning | Source |
|---|---|---|
| **Upstream** | The projects this one extends and credits: the OpenSSF model-signing library and its specification, and Sigstore's bundle formats. `weightstamp` is an independent project; upstream has neither reviewed nor endorsed it. | — |
| **Stock upstream tool** | Upstream's own released software, unmodified and unaware of this project. | — |
| **Upstream-shaped piece** | A unit of this project's code written so that it could be offered upstream as one small pull request: one small module of well under 1,000 lines, upstream's coding conventions, an Apache-2.0 header and its own tests. The shape is our preparation, not a sign that upstream wants the piece. | — |
| **Sign-off** | The `Signed-off-by:` line with which a person certifies, under the Developer Certificate of Origin, that they have the right to submit a change. Required from every contributor and added only by a person, never by an AI assistant. The owner's own sign-off is carried by the merge of every pull request (ADR 0010). | DCO 1.1 |
| **Assisted-by trailer** | The commit-message line `Assisted-by:` that discloses that a commit was written with AI assistance. Carried by every such commit. It is a disclosure, not a certification, and never replaces a sign-off. | — |

## 9. Words we avoid

| Avoid | Use instead | Why |
|---|---|---|
| *quantum-proof*, *unbreakable* | *quantum-resistant*, *post-quantum* | No algorithm is proven secure. |
| *classical* (for algorithms) | *traditional* | Matches RFC 9794. |
| *certified*, *compliant*, *validated*, *audited* | *designed to align with* | Hard rule 4. |
| *an OpenSSF or Sigstore project* | *an independent project that extends the OpenSSF model-signing library* | No affiliation or endorsement exists, and none may be implied. |
| *encrypt* (for what this tool does) | *sign* | The tool provides integrity and origin, not confidentiality. |
| *Dilithium* | *ML-DSA* | The standardised scheme differs from the round-3 submission. |
| *checksum* | *digest* | A checksum is not collision-resistant. |
| *key* (unqualified) | *private key*, *public key*, *key reference* | Avoids ambiguity about what is being passed around. |
