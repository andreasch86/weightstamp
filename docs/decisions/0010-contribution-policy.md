---
status: proposed — awaiting the owner's approval with this pull request
date: 2026-12-13
decision-makers: project owner
consulted: —
informed: —
---

# 0010 — Contribution policy

## Context and problem statement

The repository is public, the project owner reviews and merges every pull
request, and most commits are written by an AI assistant working in the
owner's sessions. The brief asks for a sign-off under the Developer
Certificate of Origin from every contributor. A sign-off is a personal
declaration: the certificate's own words are "I certify" [R-DCO]. An AI
assistant cannot make it, and upstream says so in terms: Sigstore's policy
on AI assistance forbids AI agents to add `Signed-off-by` and requires the
human submitter to add their own [R-SIGSTORE-AI-POLICY].

On 2026-12-09 the owner ruled: the owner reviews and merges every pull
request and the merge carries the owner's own sign-off; commits written
with AI assistance carry an `Assisted-by:` trailer; the assistant never
adds `Signed-off-by`. This record turns that ruling into rules a build can
check — who signs what, how the three kinds of commit are told apart, how
pull requests are merged — and sets the rest of the way of contributing:
an issue first, small pull requests, Conventional Commits, test first, and
a code of conduct.

## Decision drivers

* The owner's ruling of 2026-12-09, as above.
* A sign-off has to mean what it says. Only a person can certify the
  origin of a contribution.
* AI assistance is disclosed on every commit it touched, not in a general
  statement somewhere else.
* The commit history is evidence. The order "failing test, then the code
  that passes it" must survive the merge, or it cannot be shown later.
* What a tool can check, the build checks. What it cannot is said plainly.
* Pieces of this project may be offered upstream, so nothing here may be
  weaker than upstream's own rules [R-MT-CONTRIB], [R-SIGSTORE-AI-POLICY].
* No licence question may arise from the code of conduct's text (ADR 0004).

## Considered options

| Question | Options considered | Chosen |
|---|---|---|
| Certifying origin | Developer Certificate of Origin 1.1 sign-off · a contributor licence agreement · nothing | **Sign-off under DCO 1.1** [R-DCO] |
| Commits made in the owner's assistant sessions | the assistant signs off · the owner rewrites each commit to add a sign-off · the owner's sign-off on the merge covers them | **The owner's sign-off on the merge** |
| Disclosing AI assistance | an `Assisted-by:` trailer on each commit · a co-author line only · a general statement in the README | **`Assisted-by:` on each commit** |
| Telling the kinds of commit apart | by the commit's author · by which trailers are present · by verified signatures | **By author**, as a stated convention |
| Merge method | merge commit · squash · rebase | **Merge commit only** |
| Code of conduct | copy the Contributor Covenant · adopt it by link · write one | **Adopt version 3.0 by link** [R-COVENANT] |

## Decision outcome

### 1. Sign-off

Every commit written by a person carries that person's
`Signed-off-by: Name <e-mail>` line, with the name and e-mail address of
the commit's author. It is a statement under the Developer Certificate of
Origin, version 1.1 [R-DCO], and it is required from every human
contributor, the owner included. Contributions are taken under the
project's licence, Apache-2.0, and no other agreement is asked for.

### 2. AI assistance

* A commit written with the help of an AI tool says so, with an
  `Assisted-by:` trailer that names the tool.
* The trailer is a disclosure. It certifies nothing and never replaces a
  sign-off: a person who uses an AI tool signs off their own commits and
  answers for everything in them.
* An AI assistant never adds `Signed-off-by`, for anyone.
* Commits made in the owner's AI assistant sessions carry `Assisted-by:`
  and no sign-off. They are covered by the owner's sign-off on the merge of
  the pull request that brings them in: the owner reviews the pull request
  and, by signing the merge, certifies its content personally.

### 3. The three kinds of commit

The build decides which rule applies from the commit's author:

| Kind | Recognised by | Rule |
|---|---|---|
| The assistant's commit | author e-mail `noreply@anthropic.com` | must carry an `Assisted-by:` trailer with a value, the name of the tool; must not carry `Signed-off-by:`, as a trailer or as a line anywhere else in its message |
| An automated account's commit | author name ends in `[bot]` (Dependabot, for one) | exempt: no person wrote it, and no person can sign for it |
| A person's commit | every other commit | must carry a `Signed-off-by:` whose name and e-mail match its author |

The assistant's address is tested first, so a name ending in `[bot]` does
not exempt a commit that carries it. Merge commits inside a pull request
are skipped, and the check names each one it skipped. A pull request from
Dependabot is still merged by the owner, with the owner's sign-off on the
merge.

The build checks that the `Assisted-by:` trailer has a value, not what the
value says. The sign-off a person must carry is read from the trailers, as
Git lists them; the sign-off the assistant must not carry is looked for in
the whole message.

### 4. Merging

* **Merge commits only** [R-GH-MERGE]. A merge commit keeps every commit
  of the pull request as it was reviewed, so the test-then-code order stays
  visible, and the merge commit itself is where the owner's sign-off is
  recorded. Squashing would destroy the order; rebasing would rewrite the
  commits and leave no commit for the sign-off.
* Squash merging and rebase merging are switched off in the repository's
  settings.
* The repository setting "Require contributors to sign off on web-based
  commits" is switched on [R-GH-SIGNOFF]. GitHub documents it for commits
  made through its web interface; the page does not say whether the merge
  commit made by the "Merge pull request" button is one of them. Until the
  first merge has shown what happens, the owner checks that the merge
  message ends with the owner's `Signed-off-by:` line and types it in if it
  does not.
* `main` accepts changes by pull request only, and the `ci-gate` check must
  pass first (ADR 0001).

### 5. The way of contributing

* **An issue before a pull request.** Each change starts as an issue with
  acceptance criteria.
* **Small pull requests:** one behaviour, one decision record or one
  document.
* **Conventional Commits** [R-CONVCOMMITS], with the types `feat`, `fix`,
  `test`, `docs`, `refactor`, `build`, `ci`, `chore`, `perf`, `style` and
  `revert`.
* **Test first.** A `feat` or `fix` commit that changes a file under `src/`
  or `devtools/` comes directly after a `test` commit, and the tests of
  that `test` commit fail at it and pass at the next, with nothing under
  `tests/` and none of pytest's settings changed in between.
* **A decision record before the code it governs.**

`CONTRIBUTING.md` says the same for contributors, with the commands.

### 6. Anything offered upstream

Upstream's rules bind anything that leaves this repository for an upstream
one, whatever this record says. As read on 2026-12-13, Sigstore's policy
[R-SIGSTORE-AI-POLICY] allows contributions made with AI and requires the
assistance to be disclosed; requires an issue before a pull request for
anything but a small change, tests with every change, and pull requests of
no more than 1,000 lines of code; forbids the use of AI to speak for a
contributor in discussions; forbids AI agents to add `Signed-off-by`; lists
the promotion of personal projects among unacceptable contributions; and
says a breach may mean the immediate closure of an issue or pull request.
The library's contribution guide [R-MT-CONTRIB] asks for an issue first and
a sign-off on each commit, and squashes a pull request's commits on merge.

So: whatever is offered upstream is written and posted by the owner in the
owner's own words, discloses the assistance, carries only the owner's
sign-off, starts with an issue and stays within the size limit. The
assistant posts nothing upstream. The test-then-code history is this
project's own evidence and does not travel: upstream squashes.

### 7. Code of conduct

The project adopts the Contributor Covenant, version 3.0 [R-COVENANT], by
linking to its published text. The text is offered under CC BY-SA 4.0,
which is outside the licence rule, so it is not copied (ADR 0004); a link
raises no licence question. No contact address exists for conduct reports
yet. Until the owner names one, `CODE_OF_CONDUCT.md` sends them through
the private vulnerability reporting form [R-GH-PVR] and says plainly that
this is a stopgap that reaches only the owner.

### Consequences

* Good: every sign-off in the history is a person's own, and every
  AI-assisted commit says that it is one.
* Good: the rules for commits are checked on every pull request, and the
  test-then-code order is replayed, not merely asserted.
* Good: nothing here is weaker than upstream's rules.
* Bad: **the sign-off check on `main` reports after the fact.** It runs
  when the merge has already been pushed. It cannot stop a merge without a
  sign-off; it can only make the omission visible, and what is then done
  about it is the owner's decision.
* Bad: **telling commits apart by author is a convention, not proof.**
  Anyone can set a commit's author to the assistant's address, or to a name
  ending in `[bot]`, and so avoid the sign-off rule. Nothing in Git
  prevents it. The control is the owner's review of every pull request: a
  commit from anyone else that claims either identity is refused.
* Bad: the check on `main` asks for the sign-off of *a* person, as far as
  a tool can tell one: a name that does not end in `[bot]`, and an address
  with text on both sides of a single at sign and no white space that is
  not GitHub's `noreply@github.com`, not the assistant's and not a bot's,
  whose part before the at sign ends in `[bot]`. Nothing more is asked of
  the address. The check does not know who the owner is, and it does not
  compare the sign-off with the merge commit's author. That only the owner
  can merge is a repository setting, not something the check verifies.
* Bad: **a merge commit inside a pull request is held to none of the
  rules.** It is skipped whole, so a change that such a commit makes
  itself, beyond the merge, has no conventional subject, no test before it
  and no sign-off asked of it. The check names every merge commit it
  skipped; looking at what one changes is left to the owner's review.
* Bad: the replay judges red and green by the exit status of the test
  command. It refuses a test commit at which pytest passed, collected no
  test (exit status 5) or ended with any other status but 1, 2 or 4. It
  accepts a collection or start-up error (status 2 or 4) as red, so it
  cannot tell a failed test from a test runner that failed for another
  reason; the output of each run is kept in the job's log for a reader to
  judge.
* Bad: **the replay is evidence for the reviewer, not proof.** It refuses
  a code commit that changes its own test, and more widely any pair in
  which, between the `test` commit and the code commit, one of these
  changed: anything under `tests/`, a `conftest.py` at any depth, a
  `pytest.ini`, `.pytest.ini`, `pytest.toml` or `.pytest.toml`, or the
  `[tool.pytest]` or `[tool.pytest.ini_options]` tables of
  `pyproject.toml`. Those tables are compared as parsed TOML, so code
  commits may change the rest of that file. A side branch merged between
  the two commits counts as well, and nothing is run for such a pair.
  Nothing else that decides how the tests run is compared, and anything
  outside `tests/` that the tests import or read can still make a test
  pass dishonestly: code under `src/` or `devtools/`, for one by
  recognising what the test feeds it; a helper module elsewhere in the
  tree, which a test can import because pytest's settings put the
  repository root on the import path; and the file that a test file
  committed as a link points to. Nor are the dependencies compared: a
  pytest plugin, or another pytest, that arrives with the code commit
  through `pyproject.toml` and `uv.lock` changes how the tests run and is
  not refused, so the review of a code commit reads its lockfile diff as
  well.
* Bad: that the owner's sign-off on a merge covers the assistant's commits
  is this project's own construction. The certificate was written in 2004
  and 2006 and does not mention AI tools; what the owner's declaration
  amounts to in law for AI-assisted work is not settled by this record,
  and nothing here is legal advice.
* Bad: the first commits, pushed straight to `main` on 2026-12-09 at the
  owner's request, carry `Assisted-by:` and no sign-off, and no merge
  covers them. The owner's sign-off begins with the first merged pull
  request (plan, section 9).
* Bad: a merge commit for every pull request makes the history of `main`
  longer and less linear than squashing would.
* Bad: the stopgap for conduct reports uses a form built for another
  purpose and cannot take a report about the owner in confidence.
* Neutral: Dependabot's commits carry no person's sign-off. They change
  version pins — in `pyproject.toml` and the lockfile, the workflows and
  the hook configuration — and the owner's merge covers them like any
  other pull request.

### Confirmation

* Job `commits`, on every pull request: `python -m devtools.commits check`
  applies the subject, order and sign-off rules to each commit of the pull
  request, and `python -m devtools.commits replay` shows each `test`
  commit failing and the next commit passing, one line per pair.
* Workflow `main-signoff.yml`, on every push to `main`:
  `python -m devtools.commits merge-signoff` fails if the pushed head
  commit carries no person's `Signed-off-by:`.
* `tests/devtools/test_commits.py` builds temporary Git repositories and
  checks each rule in both directions: a person's commit without a
  matching sign-off fails; the assistant's commit fails without
  `Assisted-by:`, with an `Assisted-by:` that names nothing, and with a
  sign-off anywhere in its message; an automated account's commit is
  exempt; a merge without a person's sign-off fails; and the replay
  refuses a pair whose tests, `conftest.py` files or pytest settings
  changed between its two commits.
* The repository settings in section 4 are applied by the owner and listed
  in the pull request that brings this record. No tool in the repository
  checks them.

## Pros and cons of the options

| Question | Chosen, and why | Not chosen, and why |
|---|---|---|
| Certifying origin | **DCO sign-off.** One line per commit, no paperwork, the same mechanism upstream uses. | **A contributor licence agreement** needs an entity to hold the agreements and puts a hurdle before a first contribution. **Nothing** leaves the origin of contributions unstated. |
| The assistant's commits | **The owner's sign-off on the merge.** One personal declaration, made at the moment of review, on a commit only the owner creates. | **The assistant signs off:** not a person's declaration, and forbidden by upstream's policy. **The owner rewrites each commit:** changes reviewed commits after review and breaks the replay of the pull request as it was checked. |
| Disclosure | **`Assisted-by:` on each commit.** Visible exactly where the assistance was used, and readable by a tool. | **A co-author line only** suggests authorship, which is a different claim. **A general statement** cannot say which commits it covers. |
| Telling commits apart | **By author.** Simple, and checkable without any service. | **By trailers alone:** the rule would be chosen by the commit it is meant to judge. **Verified signatures:** stronger, but they need key management for every contributor; they can be added later without changing this rule. |
| Merge method | **Merge commit.** Keeps the reviewed commits and gives the sign-off a home. | **Squash** destroys the test-then-code order. **Rebase** rewrites the commits and leaves no merge commit. |
| Code of conduct | **Link to the Contributor Covenant 3.0.** A known text, no licence question. | **Copying it** needs the owner to admit CC BY-SA 4.0 material by name. **Writing one** adds a text nobody knows. |

## More information

* The owner applies the repository settings; the assistant's session
  cannot. The list is in the pull request description.
* Related: ADR 0001 (jobs and branch protection), ADR 0004 (licences; the
  code of conduct's text), ADR 0009 (the replay runs without the coverage
  gate), plan sections 9 and 11.
* References: [R-DCO]; [R-SIGSTORE-AI-POLICY]; [R-MT-CONTRIB];
  [R-COVENANT]; [R-CONVCOMMITS]; [R-GH-SIGNOFF]; [R-GH-MERGE];
  [R-GH-PVR]; [R-GH-BRANCHES]; [R-GH-RULESETS].
