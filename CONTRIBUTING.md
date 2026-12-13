# Contributing

Thank you for considering a contribution. `weightstamp` is a pre-release
reference implementation and is not for production use. It is an
independent project that extends the OpenSSF model-signing library; it is
not an OpenSSF or Sigstore project. The project owner reviews and merges
every pull request. The rules below are checked by the build wherever a
tool can check them; decision record
[0010](docs/decisions/0010-contribution-policy.md) gives the reasons.

By taking part you agree to follow the
[code of conduct](CODE_OF_CONDUCT.md). To report a vulnerability, follow the
[security policy](SECURITY.md) and do not open a public issue.

## The short version

1. Open an issue first, and wait for the owner to accept it.
2. Keep the pull request small: one behaviour, one decision record or one
   document.
3. Write the failing test first, as its own commit.
4. Use Conventional Commits.
5. Sign off every commit you write; disclose AI assistance.
6. Check the licence of anything you add, before you add it.
7. Run the gates locally before you push.

## An issue before a pull request

Every change starts as an issue with acceptance criteria that a reviewer
can check; the issue forms ask for them. A pull request that arrives
without an accepted issue will be asked to start again as one. The
milestones and the backlog are in [docs/plan.md](docs/plan.md), section 10.

A change that needs a design decision — a new dependency, a format, an
algorithm, a new tool — needs a decision record in
[docs/decisions/](docs/decisions/) that is accepted **before** the code is
written. The record goes in a pull request of its own.

## Small pull requests

A pull request does one thing and is small enough to review in one
sitting. Split anything larger. The owner merges with a merge commit, and
squash and rebase merging are switched off, so the commits you push are the
history the project keeps: make each one say what it does.

## Sign-off, and AI assistance

Every commit written by a person must carry that person's sign-off under
the [Developer Certificate of Origin 1.1](https://developercertificate.org/):
a line

```text
Signed-off-by: Your Name <your.address@example.org>
```

whose name and e-mail address are those of the commit's author;
`git commit -s` adds it. By signing off you state, in the words of the
certificate, that you have the right to submit the change under the
project's licence, Apache-2.0. Read the certificate before you sign: it is
short.

If an AI tool helped to write a commit, say so with a trailer that names the
tool:

```text
Assisted-by: Name of the tool (its maker)
```

The trailer discloses; it does not replace your sign-off. You answer for
everything in a commit you sign, whoever or whatever drafted it. An AI
assistant never adds a `Signed-off-by:` line, as a trailer or anywhere else
in a commit message: a sign-off is a person's own declaration. The build
counts every line that begins with `Signed-off-by:`, in any case and
however far indented, so in a commit made in the owner's AI assistant
sessions no line of the message may begin with those words, not even in
prose or in an example; wrap the line another way.

The build tells three kinds of commit apart, by author:

| Commit | Rule |
|---|---|
| Made in the owner's AI assistant sessions (author e-mail `noreply@anthropic.com`) | Must carry an `Assisted-by:` trailer that names the tool and must not carry `Signed-off-by:`. It is covered by the owner's sign-off on the merge. |
| Made by an automated account (author name ends in `[bot]`, such as Dependabot) | Exempt. |
| Every other commit | Must carry a `Signed-off-by:` whose name and e-mail match the author. |

A merge commit inside a pull request is held to none of these rules: the
build names it and leaves it to the owner's review. Keep such a commit to
the merge itself, and make any change of your own in an ordinary commit.

## Test first

For every behaviour, the failing test is committed before the code:

1. a `test:` commit that adds or changes tests under `tests/`, and fails;
2. directly after it, the `feat:` or `fix:` commit that makes it pass;
3. optionally, `refactor:` commits that keep it passing.

The build checks this for every `feat:` or `fix:` commit that changes a
file under `src/` or `devtools/`, and then replays each pair: the tests
of the `test:` commit must fail at that commit and pass at the next. A
commit that changes only configuration or documents needs no test commit.

Two things make a pair show nothing, and fail the replay. The `test:`
commit has to hold a test that fails, or that pytest cannot yet import; a
file with no test in it does not count. And between the `test:` commit and
the code commit none of these may change: nothing under `tests/`, no
`conftest.py` anywhere, no `pytest.ini`, `.pytest.ini`, `pytest.toml` or
`.pytest.toml`, and not the `[tool.pytest]` or `[tool.pytest.ini_options]`
tables of `pyproject.toml`; the rest of that file may change. That holds
for a side branch merged in between as well. The code has to pass the
tests as they were committed, under the same settings; for a pair that
changes any of these the replay runs nothing and names what changed. If a
test needs changing, change it in a new `test:` commit.

The replay is evidence for the reviewer, not proof. It counts a test that
pytest cannot import as failing, whatever the reason. It compares nothing
beyond the files and tables above, so anything outside `tests/` that the
tests import or read can still make a test pass dishonestly: code under
`src/` or `devtools/`, a helper module elsewhere in the tree (pytest's
settings put the repository root on the import path), or the file that a
test file committed as a link points to. Nor does it compare the
dependencies: a pytest plugin, or another pytest, that arrives with the
code commit through `pyproject.toml` and `uv.lock` changes how the tests
run and is not refused. Read the lockfile diff of every code commit.

Coverage is 100 % of lines and branches, with no exclusions of any kind:
`# pragma: no cover` has no effect, and there is no list of omitted files
(decision record [0009](docs/decisions/0009-coverage-policy.md)). pytest
takes its settings from `pyproject.toml` alone. Given a `pytest.toml`,
`.pytest.toml`, `pytest.ini` or `.pytest.ini` at the root, it would read
that file instead and drop the coverage gate, so `tests/conftest.py` then
stops the run before any test is collected. The build does not catch such
a file if it also keeps `tests/conftest.py` from loading and the two tests
that look for such files from running; that is left to review.

## Commit messages

[Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/):
`type(optional scope): summary`, with `!` before the colon for a breaking
change. The types in use are `feat`, `fix`, `test`, `docs`, `refactor`,
`build`, `ci`, `chore`, `perf`, `style` and `revert`.

## Licences

Check the licence of a package, and of everything it brings in, **before**
you add or upgrade it, and list them in the pull request. Only MIT,
BSD-2-Clause, BSD-3-Clause and Apache-2.0 are accepted, plus the packages
the owner has admitted by name; both lists are in `licence-policy.toml`,
and decision record
[0004](docs/decisions/0004-licensing-and-attribution-policy.md) explains
them. Anything else is not added: open an issue and the owner decides.

Do not copy code, test data or text from another project without recording
its source, version and licence in the file itself and in `NOTICE`. Every
source file starts with the project's licence header, whose text is in
decision record 0004; the build checks it on every `.py` and `.sh` file.

After any change to the dependencies, regenerate the notices (the last
command in the table below, without `--check`).

For a package whose metadata gives no licence, or only a family name such
as "BSD License", `licence-policy.toml` holds a manual determination: a
record that someone read the licence file of one release. It settles that
release only. When such a package moves to another version, or its
metadata changes, the licence gate fails until the licence file of the new
release has been read and the record brought up to date. The same kind of
record speaks for a package that is locked for another platform only and
so is missing from the bill of materials.

### New releases, and security fixes

A new release of a dependency is taken only once it is seven days old.
Dependabot waits that long before it proposes a version update, and uv
enforces the same wait itself (`exclude-newer` in `pyproject.toml`): it
will not lock a younger release for anyone. Unlike Dependabot's, uv's wait
makes no exception for a security fix, while the `audit` job fails as soon
as an advisory is published. To take a fix that is younger than seven
days, name the package in `pyproject.toml`, under `[tool.uv]`, with a
cutoff just after the release:

```toml
exclude-newer-package = { some-package = "2026-12-11T00:00:00Z" }
```

then run `uv lock --upgrade-package some-package==<fixed version>`, and
remove the line once the release is seven days old. Check the licence of
the new release as for any other update.

Dependabot's own uv may be older than the uv this project requires; while
it is, its updates of the Python tools do not arrive, and they are made by
hand with `uv lock --upgrade-package <name>`. Its log is under
*Insights → Dependency graph → Dependabot*.

Three pins in the workflows are out of Dependabot's sight and are moved by
hand. uv is pinned by its version, in `pyproject.toml` and the workflows,
and by the SHA-256 of each release archive the workflows download. The
`secrets` job builds gitleaks from the commit its release tag names. The
Go release that builds it is pinned by its version and by the SHA-256 of
its archive for Linux on x86-64: take the value from go.dev's list of
releases, check it against the archive you download yourself, and change
the version and the checksum together. The jobs refuse an archive whose
checksum does not match.

## Wording

The project never claims an assessment it has not had, or a property no one
can promise. The words "certified", "compliant", "compliance", "validated",
"audited", "quantum-proof", "future-proof", "unbreakable" and
"military-grade" fail the build wherever they appear, unless the sentence is
a disclaimer listed word for word in `wording-allow.toml`. That holds for a
word between underscores, in prose or in an identifier, and for a word with
a character inside it that shows nothing, such as a soft hyphen, a
zero-width space or a mark of text direction: every character that Unicode
calls default-ignorable is left out before the words are sought. A
character reference such as `&shy;` is read as written, not decoded. It
holds for the three hyphenated words written with a space, an underscore,
another dash, one line break or no hyphen at all, though not with a blank
line between the halves. So honest phrases fail too: "a future proof of
the bound" is read as the claim, and must be reworded, for example as "a
later proof of the bound". The allow-list is not for such phrases. For a
standard, write "designed to align with"; for another project, "compatible
with". Nothing may suggest that the upstream projects have reviewed or
endorsed this one.

## Running the gates locally

You need [uv](https://docs.astral.sh/uv/) 0.13.15 or a later 0.13 release,
and Git. The build uses Python 3.12. Left to itself, uv takes the first
Python from 3.12 on that it finds, so ask for the same one; uv fetches it
if you do not have it:

```console
uv sync --locked --python 3.12
```

That installs the locked tools into `.venv`, and the commands below use it.
Every gate below is the command the build runs.

| Gate | Command |
|---|---|
| Lint | `uv run --locked ruff check .` |
| Formatting | `uv run --locked ruff format --check .` |
| Typing | `uv run --locked mypy` |
| Import contracts | `uv run --locked lint-imports` |
| Tests and coverage | `uv run --locked pytest` |
| Licence headers | `uv run --locked python -m devtools.headers` |
| Wording | `uv run --locked python -m devtools.wording` |
| Documents | `uv run --locked python -m devtools.docscheck` |
| Commits of your branch | `uv run --locked python -m devtools.commits check --base origin/main --head HEAD` |
| Red then green | `uv run --locked python -m devtools.commits replay --base origin/main --head HEAD` |
| Lockfile | `uv lock --check` |
| Known vulnerabilities | `uv run --locked pip-audit` |
| Workflows | `uv run --locked zizmor --offline .github/workflows` |
| Build | `uv build` |
| Bill of materials | `uv run --locked cyclonedx-py environment --pyproject pyproject.toml --sv 1.7 --of JSON --output-reproducible -o sbom.cdx.json` |
| Licences | `uv run --locked python -m devtools.licences check sbom.cdx.json --policy licence-policy.toml --lock uv.lock` |
| Notices | `uv run --locked python -m devtools.licences notices sbom.cdx.json --policy licence-policy.toml --check THIRD_PARTY_NOTICES.md` |

The last three run in that order: the licence gate and the notices are
judged on the bill of materials, which describes the environment it is
written in. The build writes it on Linux with Python 3.12, and that is
where the licence gate and the notices are judged. One locked package,
`colorama`, is installed on Windows only. The licence gate covers it on
every platform: `--lock uv.lock` makes it compare the lockfile with the
bill of materials, and `licence-policy.toml` records that package's
licence. The notices list what is installed, so on Windows the notices
check reports a difference from the committed file; that is expected
there, and only there.

The documents check reads the forms these documents use; it is not a
Markdown parser. Start every table row with `|`, keep code fences out of
block quotes, and write a link either inline or with a definition of its
label in the same file. It reads the lines of a paragraph as one, so a
group of tags, a reference-style link or an HTML element may be wrapped
over several lines. A tag ends where its name ends, so `[R-DCO: section 1]`
cites `R-DCO`; tags joined by a slash are each checked, and a name inside
a web address, a run of characters with `://` in it, is not a tag. An
empty `href` or `src` is a link within the same page. The module
`devtools/docscheck.py` lists what it does not see.

zizmor runs with `--offline` everywhere. Left to itself it goes online
whenever a GitHub token is in the environment, and would then run audits
on your machine that the build, which has no token, never runs.

Some checks run only on GitHub: CodeQL, dependency review, the scan for
committed secrets, and the tests on macOS, Windows and a newer Python.

Hooks are optional. The hook runner is not among the locked tools: bring
[prek](https://github.com/j178/prek) or
[pre-commit](https://pre-commit.com/) from your own tooling, for example
with `uv tool install prek`. Then `prek install` (or `pre-commit install`)
sets up the hooks in `.pre-commit-config.yaml`: the quick checks before
each commit, the form of the commit message as you write it, and the tests
and the commit rules before each push. They run the same commands as the
build; the build, not the hooks, is what decides.

## What the owner does

The owner reviews and merges every pull request, with a merge commit that
carries the owner's own sign-off. `ci-gate`, the one required check, must
pass first. Contributions are accepted under the project's licence,
Apache-2.0, and no other agreement is asked for.

## Contributing upstream

This repository is not a route into the upstream projects. Anything offered
to the OpenSSF model-signing library or to Sigstore is written and posted
by a person, in their own words, under those projects' own rules, which
include a policy on AI assistance.
