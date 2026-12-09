# Outreach plan — how to spread the word, and when

**Status:** draft for the owner · **Researched:** 2026-12-09 (channel rules,
event dates and deadlines were read from official pages on that day; all of
them can change, so each is re-checked before it is relied on).

## The short version

There is nothing to run yet, so there is nothing to announce yet. Publicity
now would spend the project's credibility before it has any, and would put a
public launch ahead of the first conversation with the upstream maintainers
— who have a written rule against promoting personal projects in their
spaces. Word spreads best here in four stages, each unlocked by something
real: **listen and help → show working code → contribute where invited →
talk about evidence.**

## Ground rules at every stage

1. **You publish everything yourself, under your own name.** I prepare
   drafts, facts and checklists only.
2. **Some venues forbid AI-written text.** For Hacker News, Lobsters,
   Mastodon (infosec.exchange), the Reddit communities, discuss.python.org,
   any upstream issue, pull request, chat or meeting document, and
   conference proposals that say so, you write every word; I supply facts
   and a checklist. Elsewhere a draft is acceptable with a plain disclosure
   of AI assistance.
3. **Every appearance carries four things:** the pre-release notice; the
   statement that the project was written with AI assistance; a link to the
   limitations; and one sentence saying the project is independent and not
   affiliated with or endorsed by OpenSSF, Sigstore or anyone else.
4. **Say what the software does and name the algorithms** ("a post-quantum
   signature, ML-DSA-87"), and link the dated algorithm status review. Never
   "quantum-proof", "future-proof", "unbreakable", "military-grade" or
   "recommended by" any agency. Never certified, validated, audited or
   compliant.
5. **Never use the news as a reason to adopt.** Nothing is timed to, or
   justified by, the cryptography disclosures of December 2026.
6. **Ask for review; never issue a challenge.** "Nobody has broken it" is
   not evidence, and "try to break it" contests are a classic warning sign
   of poor cryptographic software.
7. **Upstream spaces are for helping, not announcing.** No links to this
   repository in Sigstore or OpenSSF issue trackers, chat, mailing lists or
   meeting notes unless someone asks where the work lives — then answer once,
   plainly.

## Stage 0 — planning only (now)

**Do**

* Keep the public repository honest: the notice first, the independence
  statement, the limitations, and only badges that state facts.
* **Listen.** Attend the OpenSSF Model Signing meeting (every fourth
  Wednesday, 16:00 UTC — by the calendar's recurrence the next are
  16 December 2026 and 13 January 2027), the AI/ML Security working group
  (7 January 2027, 19:00 UTC) and Sigstore's cryptography session
  (12 January 2027, 10:00 New York time). Read the NIST post-quantum forum
  and the IETF hybrid-schemes list; do not post there. Confirm each date on
  the day.
* **Make the first upstream contact:** your own short comment on the
  existing issue, offering help and asking questions (see
  [`../upstream/proposal-draft.md`](../upstream/proposal-draft.md)).

**Do not, yet**

* No "Show HN", Reddit, Hugging Face, newsletter, podcast or curated-list
  submission. No launch or status post on social media before the upstream
  comment has been made. No placeholder upload to the package index. No
  tagging of upstream projects or maintainers.
* No conference proposals: every call that closes in the next two months
  (for example PyCon US on 19 December 2026 and OWASP Global AppSec EU on
  29 January 2027) closes before there is working code to show.

## Stage 1 — first working release

**Entry condition:** signing and verifying both signatures works from a
documented quick start; the tamper tests exist; `SECURITY.md` gives a
private reporting route; and your upstream comment has already been posted,
so maintainers do not first hear of the project from a public launch.

**Do — once each, by you, spread over a week or two**

| Where | What | Note |
|---|---|---|
| Python package index | A pre-release, with the notice as the first line of the description | The name is claimed only by a real upload |
| python-announce-list | One short release note | — |
| Hugging Face forums, "Show and Tell" | A worked example on a real public model | — |
| Hacker News, "Show HN" | A post written entirely by hand | Something people can run is required |
| Security newsletters with a reader route (tl;dr sec, Risky Bulletin, Feisty Duck) | One note each | — |
| Developer newsletters with open submission (PyCoder's Weekly, Changelog News, Console) | One submission each | — |
| Monthly tool or showcase threads on r/netsec and r/Python | One entry each, after reading the live rules | Hand-written |
| Your own accounts (Mastodon, Bluesky, LinkedIn) | One post | Hand-written where the server's rules require |
| London meetups (for example DC4420, PyData London) | Offer a short talk | Confirm current rules with the organisers |

**Assets I prepare for this stage (drafts for your review):** the
five-minute quick start, executed in CI; a short terminal recording; a
worked example on a public model; a fair comparison with other approaches; a
"how this relates to upstream" page; a roadmap that says what is not done;
the changelog; signed releases.

**Do not, yet**

* No announcement in upstream chat, lists, trackers or meeting notes. No
  pitch to the OpenSSF or Sigstore blogs. No submission to curated lists
  that defer projects younger than 90 days. No podcast conversation about
  upstream's decisions before the maintainers know.

## Stage 2 — after upstream has engaged

**Entry condition:** a maintainer has replied or invited something.

* One agenda item at the Model Signing meeting, in the shape upstream uses
  (about ten minutes, tied to an existing issue), on a single gap — for
  example how a verifier should treat a model carrying both a traditional
  and an ML-DSA signature. A discussion, not a presentation of this project.
* Small contributions under upstream's rules: an issue first; under 1,000
  lines; tests; AI assistance disclosed; your own sign-off.
* Offer implementation experience to the Coalition for Secure AI's
  supply-chain workstream, and propose a topic to an open-source security
  podcast — after telling the maintainers.
* **Never** describe the project as endorsed, adopted, reviewed or "in
  collaboration with" anyone unless they have said exactly that in writing.
  A reply on an issue is not an endorsement. Re-read any maintainer's words
  at source before quoting them.

## Stage 3 — mature

**Entry condition:** measurements and evidence published; stable
pre-releases; ideally contributions merged upstream.

* A first full conference talk in the second half of 2027. Candidates whose
  dates were confirmed on 2026-12-09 but whose calls were not yet open: Open
  Source Summit Europe (Glasgow, 20–22 September 2027); the PKI Consortium's
  post-quantum conference (Toronto and online, 16–18 November 2027); PyTorch
  Conference (6–7 October 2027); a security day beside KubeCon North America
  (8–11 November 2027); OWASP Global AppSec USA (September 2027); then
  FOSDEM 2028.
* Submission to curated lists; a small, neutral, disclosed edit to community
  reference material where relevant.
* Seek an independent review — and afterwards say only what the reviewer
  has agreed, in its exact scope. The pre-release notice stays until then.

## Outreach drafts in the backlog (drafts only; you publish)

The brief names three, each raised as an issue in the "Upstream proposal"
milestone: a documentation site on GitHub Pages (Stage 1); a technical
write-up (Stage 1, published by you); a conference talk proposal (Stage 3).

## How we will know it is working

Not stars. In order of value: an upstream maintainer engaging with the
questions; a small fix accepted upstream; test vectors reused by another
implementation; issues opened by real users; a citation; an invitation to
present a gap at the Model Signing meeting.

## Dates to re-check

| When | What |
|---|---|
| On the day | Every upstream meeting (published schedules and calendars disagree, and meetings are sometimes cancelled) |
| Mid-January 2027 | Calls for Open Source Summit North America; announcements for EuroPython 2027 |
| From January 2027 | Calls for UK BSides events |
| March 2027 | Calls for DEF CON 35 villages and OWASP Global AppSec USA |
| April–May 2027 | Calls for Open Source Summit Europe, PyTorch Conference, KubeCon North America co-located days |
| Late October 2027 | FOSDEM 2028 devroom calls |

## Limits of this research

Desk research by an AI assistant on one day. Chat spaces that need a login
were not read. Several 2027 events had not published dates or calls. Nothing
was posted, submitted or registered anywhere.
