# Security policy

> Pre-release reference implementation. Not independently audited. Not for production use. Provided as is, without warranty.

`weightstamp` is at an early stage. It has had no independent security
review, and nothing here should be relied on to protect a real system. The
[limitations](docs/assurance/limitations.md) say what it does not do and
does not claim.

## Reporting a vulnerability

Report it privately, through GitHub's private vulnerability reporting for
this repository:

**<https://github.com/andreasch86/weightstamp/security/advisories/new>**

The same form opens from the repository's security tab, under *Report a
vulnerability*. Only the repository's maintainers can read what you send.
No e-mail address is published for reports.

Please do not open a public issue, pull request or discussion about a
suspected vulnerability. If the form is not available to you, ask for a
private channel in public, without details: open an issue with the
[bug report form](https://github.com/andreasch86/weightstamp/issues/new?template=bug.yml),
write "Security report: private channel needed" in its first field and
"not applicable" in the others, and tick its last box, which says that the
issue holds no details of a vulnerability. Say nothing more there. Blank
issues are switched off, so that form is the way to do it.

A useful report says:

* the commit or version affected (`weightstamp --version`);
* what you did, what happened and what you expected instead;
* the smallest set of files or commands that shows the problem;
* what an attacker gains, as far as you can tell;
* whether anyone else already knows;
* whether an AI tool helped to find the problem or to write the report.

## What to expect

* **Best effort.** The project is maintained in spare time. There are no
  guaranteed response times and no service levels of any kind.
* The maintainer aims to acknowledge each report, and then to say whether
  it is accepted as a vulnerability and what is planned.
* An accepted report is handled in a private GitHub security advisory,
  where you can follow and discuss the fix. Credit in the published
  advisory is offered unless you ask not to be named.
* Please allow reasonable time for a fix before you publish. The
  maintainer will try to agree a date of publication with you.
* **No bounty.** The project pays no rewards.

## Supported versions

No release has been published. Only the current `main` branch is
maintained, and fixes are made there.

## In scope

* The code in this repository: the `weightstamp` package and its command
  line.
* The development tools and continuous-integration workflows in this
  repository, where a flaw could let someone alter the repository, its
  checks or what it publishes.
* A document here that would lead a careful reader into insecure use.

## Out of scope

* **Vulnerabilities in other projects** — the OpenSSF model-signing
  library, Sigstore's formats and clients, the Python `cryptography`
  package or any other dependency. Report those to the project concerned,
  under its own policy. If one changes how safely this project can be used,
  a private report here as well is welcome.
* **Limitations the project already states.** The
  [limitations](docs/assurance/limitations.md) are known and published; an
  ordinary issue is the place to discuss them.
* **The standing of an algorithm.** Published research on ML-DSA, ECDSA or
  a hash function belongs in an ordinary issue, where it feeds the
  [algorithm status review](docs/assurance/algorithm-status.md).
* Findings that need a machine or an account the attacker already
  controls, and reports about GitHub itself.

## What this policy is not

This policy describes how reports are handled. It is not a statement that
the project has been assessed by anyone: as the notice at the top says, it
has not.
