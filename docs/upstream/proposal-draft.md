# Draft proposal to the upstream maintainers

**Status:** draft for the owner. Nothing here has been posted, and nothing
will be posted by an AI assistant.

## Read this first

* **Rewrite it in your own words before posting.** Sigstore's policy on AI
  assistance — already cited by a maintainer on this very issue — says
  contributors must disclose AI assistance and must not use AI to speak for
  them. Treat the text below as briefing notes, not as a message to paste.
* **Post it as a comment on the existing open issue** on this topic,
  `sigstore/model-transparency` **#595** (an earlier discussion was
  reportedly redirected there); do not open a second issue.
* **Re-read the quoted positions at source first.** They were read through a
  summarising tool (see the upstream review).
* **Keep it short.** Maintainer time is thin. Ask questions; do not present a
  finished design or promote this repository.
* Consider asking for ten minutes at the Model Signing meeting (every fourth
  Wednesday, 16:00 UTC) rather than relying on the issue alone.

## Draft comment for issue #595

*Illustrative wording only, to show length and tone. Do not paste it.*

> Hello — I'd like to help with post-quantum signing for model-signing, and
> to check where help is wanted before writing anything for this repository.
>
> **What I understand so far** (please correct me):
>
> * Sigstore's direction is ML-DSA only, in bundle v2, with no hybrid
>   bundles, and the Sigstore method here is expected to pick that up from
>   sigstore-python.
> * The key, certificate and PKCS #11 methods are this project's own code
>   and are ECDSA-only today, so they may not get ML-DSA automatically.
> * The earlier pull request was closed mainly because of timing and its
>   choice of library. Since then `cryptography`, already a dependency here,
>   ships ML-DSA in its wheels.
>
> **Questions:**
>
> 1. For the key and certificate methods, would you rather they were rebuilt
>    on sigstore-python's planned v2 interfaces, or kept as local code that
>    follows the bundle v2 unlogged-key and certificate layouts?
> 2. Is there anything you would *not* want an outside contributor to touch
>    while bundle v2 is still marked unstable?
> 3. The specification has no ML-DSA entry in its algorithm registry and no
>    mapping onto bundle v2. Would an issue there, followed by test vectors
>    and test-suite cases, be welcome — or is it too early?
> 4. For the transition, Sigstore leaves policy to applications. If a model
>    carries both a traditional and an ML-DSA signature as two separate
>    bundles, should verification be able to require all of them? The
>    multi-claim proposal currently accepts the first that verifies. Is that
>    discussion the right place to raise it?
>
> **What I can offer**, in small pieces and only where wanted:
>
> * an out-of-tree prototype of the key and certificate methods with ML-DSA,
>   using only `cryptography` and tracking the bundle v2 draft, with test
>   vectors others can check their implementations against;
> * a small fix and negative test so that an envelope with more than one
>   signature is rejected, as the bundle specification requires;
> * moving the documentation's examples from P-256 to P-384.
>
> I am not proposing hybrid or composite signatures inside a bundle, a new
> format, or a new command here.
>
> [Add your own disclosure of AI assistance here, in your own words.
> Upstream requires one, and only you can truthfully say what you checked
> and what you wrote.]

## Draft outline for an issue in the specification repository

Only if the answer to question 3 is "yes, welcome". Title along the lines of
*"Post-quantum readiness: optional key types, bundle v2 mapping and test
vectors"*. Points to make, briefly:

* the algorithm registry lists three required curves and has no way to mark
  a key type optional or experimental, although the specification text
  promises required and optional key types;
* the specification pins today's bundle version and requires the public-key
  hint, which bundle v2 removes;
* the registry says any change must be reflected in the test suite, which
  today generates only the three curves;
* an offer: registry wording, a mapping note, static test vectors and
  optional test-suite cases, each as a separate small pull request.

## What is deliberately left out

* Hybrid or composite signatures as an upstream change — declined by
  Sigstore. The gap this project documents instead is the missing
  *verification policy* for two separate signatures (question 4).
* Cloud key services — an upstream pull request already exists.
* Any claim about this project's quality or status.
