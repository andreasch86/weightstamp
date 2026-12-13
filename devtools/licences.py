# Copyright 2026 The weightstamp Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Licence gate and generator of the third-party notices (ADR 0004).

Both sub-commands read a CycloneDX bill of materials in JSON and the policy
file ``licence-policy.toml``.

``check`` works out one SPDX expression for every component and passes it
if:

* it is one of the policy's ``allowed`` licences;
* it is a choice (``A OR B``) with at least one acceptable member, or a
  combination (``A AND B``) whose members are all acceptable; or
* the policy holds a named exception for that package and the licence the
  exception records is still what the bill of materials says.

It fails on a licence that is not allowed, on a named exception whose
recorded licence no longer matches, and on a licence that is missing,
unknown or ambiguous unless the policy records a manual determination for
that exact package. A licence given as a plain name is read only through the
policy's reviewed tables: ``spellings`` maps a name to one identifier;
``ambiguous`` lists names such as the trove classifier "BSD License" that do
not say which licence is meant, and such a name is settled only by a
specific identifier beside it or by a manual determination that it can
denote. A manual determination is the record of one inspection: it names
the version that was inspected and the licence entries the bill of
materials gave for it, and it settles that release with those entries and
nothing else. For another version, or other entries, the gate fails until
the determination has been made again. The project's own root component is
skipped. Exceptions that match no component, and determinations that are
not needed, are reported without failing.

A bill of materials describes the environment it was written in, on one
platform. With ``--lock uv.lock``, ``check`` also reads the lockfile, which
holds the packages of every platform, and fails on a locked package that is
not a component of the bill of materials in that very version - one that is
installed only elsewhere, such as a dependency for Windows alone - unless a
manual determination records an inspection of that version. Such a package
is then held to the same rule as a component.

``notices`` writes ``THIRD_PARTY_NOTICES.md`` from the bill of materials, or
with ``--check`` fails if the committed file differs from what it would
write. It lists what the bill of materials lists, so a package that is
installed only on another platform is not in it.

Run as ``python -m devtools.licences check sbom.cdx.json --lock uv.lock``
and ``python -m devtools.licences notices sbom.cdx.json`` from the
repository root.
"""

import argparse
from collections.abc import Iterator, Mapping, Sequence
import dataclasses
import datetime
import difflib
import json
import pathlib
import re
import sys
import tomllib
from typing import Any, Final


POLICY_FILE: Final = "licence-policy.toml"
NOTICES_FILE: Final = "THIRD_PARTY_NOTICES.md"

NO_COPYRIGHT: Final = (
    "Copyright notice not present in package metadata; see the licence file "
    "distributed with the package"
)

SCOPES: Final = ("runtime", "development")

_POLICY_KEYS: Final = (
    "allowed",
    "spellings",
    "ambiguous",
    "exceptions",
    "determinations",
)
_EXCEPTION_KEYS: Final = ("name", "licence", "scope", "reason", "ruled")
_DETERMINATION_KEYS: Final = (
    "name",
    "version",
    "declared",
    "licence",
    "evidence",
    "date",
)

_NOTICES_HEADER: Final = f"""\
# Third-party notices

<!-- Generated file. Do not edit it by hand. -->

This file is generated from the project's software bill of materials by

```text
python -m devtools.licences notices sbom.cdx.json --policy {POLICY_FILE}
```

and the build fails if the committed copy differs from what that command
writes. It lists every package in the bill of materials with its licence:
the one the bill of materials gives or, where that is missing or ambiguous,
the one recorded by a manual determination in `{POLICY_FILE}`, which
is then marked. Where a package offers a choice of licences, the one relied
on is given. A package marked *named exception* is outside the project's
licence rule and was admitted by name by the project owner; the same file
holds the reason and the date of each ruling, and decision record 0004
explains the rule.

"""

_OPERATORS: Final = ("AND", "OR", "WITH")
_IDENTIFIER: Final = re.compile(r"[A-Za-z0-9.:+-]+")
_TOKEN: Final = re.compile(r"\(|\)|[^\s()]+")


class PolicyError(Exception):
    """The policy file cannot be read or is not of the expected shape."""


class BomError(Exception):
    """The bill of materials cannot be read or is not CycloneDX JSON."""


class LockError(Exception):
    """The lockfile cannot be read or is not a uv lockfile."""


class _MalformedError(Exception):
    """A string is not an SPDX expression."""


@dataclasses.dataclass(frozen=True)
class Compound:
    """Several licences joined by one operator.

    Attributes:
        operator: ``"AND"`` or ``"OR"``.
        members: The joined expressions, at least two.
    """

    operator: str
    members: tuple["Expression", ...]


# One licence - an SPDX identifier, or `identifier WITH exception` - or a
# compound of them.
type Expression = str | Compound


def _join(operator: str, members: Sequence[Expression]) -> Expression:
    # Builds a compound, flattening `A OR (B OR C)` and a single member.
    flat: list[Expression] = []
    for member in members:
        if isinstance(member, Compound) and member.operator == operator:
            flat.extend(member.members)
        else:
            flat.append(member)
    return flat[0] if len(flat) == 1 else Compound(operator, tuple(flat))


class _Parser:
    """Recursive-descent parser: ``WITH`` binds tighter than ``AND``."""

    def __init__(self, tokens: Sequence[str]) -> None:
        self._tokens = list(tokens)

    def _next_is(self, operator: str) -> bool:
        return bool(self._tokens) and self._tokens[0].upper() == operator

    def _take(self) -> str:
        if not self._tokens:
            raise _MalformedError
        return self._tokens.pop(0)

    def _identifier(self) -> str:
        token = self._take()
        if not _IDENTIFIER.fullmatch(token) or token.upper() in _OPERATORS:
            raise _MalformedError
        return token

    def _licence(self) -> Expression:
        if self._tokens[:1] == ["("]:
            self._take()
            inner = self._choice()
            if self._take() != ")":
                raise _MalformedError
            return inner
        licence = self._identifier()
        if self._next_is("WITH"):
            self._take()
            licence = f"{licence} WITH {self._identifier()}"
        return licence

    def _combination(self) -> Expression:
        members = [self._licence()]
        while self._next_is("AND"):
            self._take()
            members.append(self._licence())
        return _join("AND", members)

    def _choice(self) -> Expression:
        members = [self._combination()]
        while self._next_is("OR"):
            self._take()
            members.append(self._combination())
        return _join("OR", members)

    def parse(self) -> Expression:
        expression = self._choice()
        if self._tokens:
            raise _MalformedError
        return expression


def parse_expression(text: str) -> Expression | None:
    """Parses an SPDX licence expression.

    Args:
        text: For example ``MIT`` or ``Apache-2.0 OR BSD-3-Clause``.

    Returns:
        The expression, or ``None`` if ``text`` is not one.
    """
    try:
        return _Parser(_TOKEN.findall(text)).parse()
    except _MalformedError:
        return None


def show(expression: Expression) -> str:
    """Writes an expression in SPDX syntax.

    Args:
        expression: A parsed expression.

    Returns:
        Its text, with brackets around nested compounds.
    """
    if isinstance(expression, str):
        return expression
    parts = [
        f"({show(member)})" if isinstance(member, Compound) else member
        for member in expression.members
    ]
    return f" {expression.operator} ".join(parts)


def _key(expression: Expression) -> str:
    # A form in which case and the order of members do not matter.
    if isinstance(expression, str):
        return expression.casefold()
    members = sorted(_key(member) for member in expression.members)
    return "(" + f" {expression.operator} ".join(members) + ")"


def _leaves(expression: Expression) -> Iterator[str]:
    if isinstance(expression, str):
        yield expression.casefold()
    else:
        for member in expression.members:
            yield from _leaves(member)


@dataclasses.dataclass(frozen=True)
class NamedException:
    """One package admitted by name by the project owner.

    Attributes:
        name: The package, as the owner's ruling names it.
        licence: The licence recorded when the exception was granted.
        scope: ``runtime`` or ``development``. A record only: a bill of
            materials does not say how a package is used.
        reason: Why the package is needed.
        ruled: The date of the owner's ruling.
    """

    name: str
    licence: Expression
    scope: str
    reason: str
    ruled: datetime.date


@dataclasses.dataclass(frozen=True)
class Determination:
    """A recorded inspection that settles a package's licence.

    Attributes:
        name: The package.
        version: The version that was inspected.
        declared: The licence entries the bill of materials gave for that
            version, as written; empty if it gave none.
        licence: The conclusion.
        evidence: What was inspected.
        date: When.
    """

    name: str
    version: str
    declared: tuple[str, ...]
    licence: Expression
    evidence: str
    date: datetime.date


@dataclasses.dataclass(frozen=True)
class Policy:
    """The content of ``licence-policy.toml``.

    Attributes:
        allowed: The allowed identifiers, case-folded.
        spellings: Plain names that mean exactly one licence.
        ambiguous: Plain names that do not say which licence they mean,
            each with the case-folded identifiers it may denote.
        exceptions: Named exceptions by normalised package name.
        determinations: Manual determinations by normalised package name.
    """

    allowed: frozenset[str]
    spellings: Mapping[str, Expression]
    ambiguous: Mapping[str, frozenset[str]]
    exceptions: Mapping[str, NamedException]
    determinations: Mapping[str, Determination]


def package_key(name: str) -> str:
    """Normalises a package name as the Python package index does.

    Args:
        name: For example ``typing_extensions``.

    Returns:
        Lower case, with runs of ``-``, ``_`` and ``.`` as one ``-``.
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def _spelling_key(name: str) -> str:
    return " ".join(name.split()).casefold()


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _licence_field(where: str, value: object) -> Expression:
    parsed = parse_expression(value) if isinstance(value, str) else None
    if parsed is None:
        raise PolicyError(f"{where} is not an SPDX expression")
    return parsed


def _table(document: Mapping[str, Any], name: str) -> dict[str, Any]:
    table = document.get(name, {})
    if not isinstance(table, dict):
        raise PolicyError(f"{name} must be a table")
    return table


def _records(
    document: Mapping[str, Any], table: str, keys: Sequence[str]
) -> Iterator[tuple[str, dict[str, Any]]]:
    # The `[[table]]` entries, each checked to have exactly `keys`: the
    # last a date, `declared` a list of texts, the others text. No package
    # twice.
    entries = document.get(table, [])
    if not isinstance(entries, list):
        raise PolicyError(f"{table} must be a list of [[{table}]] tables")
    *texts, day = (key for key in keys if key != "declared")
    seen: set[str] = set()
    for number, entry in enumerate(entries, start=1):
        where = f"{table} entry {number}"
        if not isinstance(entry, dict) or set(entry) != set(keys):
            raise PolicyError(
                f"{where} needs exactly the keys {', '.join(keys)}"
            )
        if not all(_text(entry[key]) for key in texts):
            raise PolicyError(
                f"{where}: {', '.join(texts)} must each be non-empty text"
            )
        if type(entry[day]) is not datetime.date:
            raise PolicyError(f"{where}: {day} must be a date, YYYY-MM-DD")
        declared = entry.get("declared", [])
        if not isinstance(declared, list) or not all(map(_text, declared)):
            raise PolicyError(
                f"{where}: declared must be a list of the licence entries "
                "the bill of materials gives, each non-empty text; an empty "
                "list if it gives none"
            )
        name = package_key(entry["name"])
        if name in seen:
            raise PolicyError(f"{where}: {entry['name']} is listed twice")
        seen.add(name)
        yield name, entry


def load_policy(path: pathlib.Path) -> Policy:
    """Reads and checks the policy file.

    Args:
        path: The TOML file: the list ``allowed``, the tables
            ``[spellings]`` and ``[ambiguous]``, and the lists
            ``[[exceptions]]`` and ``[[determinations]]``.

    Returns:
        The policy.

    Raises:
        PolicyError: If the file cannot be read or any part of it is not
            of the expected shape.
    """
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise PolicyError(f"cannot be read: {error}") from error
    unknown = sorted(set(document) - set(_POLICY_KEYS))
    if unknown:
        raise PolicyError(f"unknown top-level key(s): {', '.join(unknown)}")

    allowed = document.get("allowed")
    if (
        not isinstance(allowed, list)
        or not allowed
        or not all(
            isinstance(item, str) and _IDENTIFIER.fullmatch(item)
            for item in allowed
        )
    ):
        raise PolicyError(
            "allowed must be a non-empty list of SPDX identifiers"
        )

    spellings = {
        _spelling_key(name): _licence_field(f"spellings: {name!r}", licence)
        for name, licence in _table(document, "spellings").items()
    }
    ambiguous = {}
    for name, members in _table(document, "ambiguous").items():
        if (
            not isinstance(members, list)
            or not members
            or not all(isinstance(member, str) for member in members)
        ):
            raise PolicyError(
                f"ambiguous: {name!r} needs a non-empty list of identifiers"
            )
        if _spelling_key(name) in spellings:
            raise PolicyError(f"{name!r} is in both spellings and ambiguous")
        ambiguous[_spelling_key(name)] = frozenset(
            member.casefold() for member in members
        )

    exceptions = {}
    for key, entry in _records(document, "exceptions", _EXCEPTION_KEYS):
        if entry["scope"] not in SCOPES:
            raise PolicyError(
                f"exception for {entry['name']}: scope must be one of "
                f"{', '.join(SCOPES)}"
            )
        exceptions[key] = NamedException(
            name=entry["name"],
            licence=_licence_field(
                f"exception for {entry['name']}: licence", entry["licence"]
            ),
            scope=entry["scope"],
            reason=entry["reason"],
            ruled=entry["ruled"],
        )

    determinations = {}
    for key, entry in _records(document, "determinations", _DETERMINATION_KEYS):
        determinations[key] = Determination(
            name=entry["name"],
            version=entry["version"].strip(),
            declared=tuple(item.strip() for item in entry["declared"]),
            licence=_licence_field(
                f"determination for {entry['name']}: licence", entry["licence"]
            ),
            evidence=entry["evidence"],
            date=entry["date"],
        )

    return Policy(
        allowed=frozenset(item.casefold() for item in allowed),
        spellings=spellings,
        ambiguous=ambiguous,
        exceptions=exceptions,
        determinations=determinations,
    )


@dataclasses.dataclass(frozen=True)
class Component:
    """One component of the bill of materials.

    Attributes:
        name: The package name.
        version: Its version; empty if the bill of materials has none.
        declared: The licence entries as written, each ``(kind, value)``
            with kind ``id``, ``expression`` or ``name``.
        notice: The copyright notice; empty if there is none.
    """

    name: str
    version: str
    declared: tuple[tuple[str, str], ...]
    notice: str


def _licence_entry(entry: object) -> tuple[str, str] | None:
    # One item of a component's `licenses` list, or None if it has no
    # recognisable form.
    if not isinstance(entry, dict):
        return None
    licence = entry.get("license")
    candidates = [("expression", entry.get("expression"))]
    if isinstance(licence, dict):
        candidates += [("id", licence.get("id")), ("name", licence.get("name"))]
    for kind, value in candidates:
        if isinstance(value, str) and value.strip():
            return kind, value.strip()
    return None


def _components(items: object, where: str) -> Iterator[Component]:
    if not isinstance(items, list):
        raise BomError(f"{where} is not a list")
    for position, item in enumerate(items, start=1):
        here = f"{where}[{position}]"
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise BomError(f"{here} is not a component with a name")
        entries = item.get("licenses", [])
        if not isinstance(entries, list):
            raise BomError(f"{here} ({item['name']}): licenses is not a list")
        declared = [_licence_entry(entry) for entry in entries]
        if None in declared:
            raise BomError(
                f"{here} ({item['name']}): a licence entry is neither an "
                "expression nor a licence with an id or a name"
            )
        notice = item.get("copyright")
        yield Component(
            name=item["name"],
            version=str(item.get("version", "")),
            declared=tuple(entry for entry in declared if entry is not None),
            notice=" ".join(notice.split()) if isinstance(notice, str) else "",
        )
        yield from _components(item.get("components", []), f"{here}.components")


def read_bom(path: pathlib.Path) -> list[Component]:
    """Reads the components of a CycloneDX JSON bill of materials.

    The root component, ``metadata.component``, is the project itself: it is
    not returned, and neither is a component of the same name.

    Args:
        path: The JSON file.

    Returns:
        The components, nested ones included, sorted by name and version.

    Raises:
        BomError: If the file cannot be read or is not of that format.
    """
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BomError(f"cannot be read: {error}") from error
    if (
        not isinstance(document, dict)
        or document.get("bomFormat") != "CycloneDX"
    ):
        raise BomError("is not a CycloneDX bill of materials in JSON")
    metadata = document.get("metadata")
    root = metadata.get("component") if isinstance(metadata, dict) else None
    root_name = root.get("name") if isinstance(root, dict) else None
    skipped = package_key(root_name) if isinstance(root_name, str) else None
    components = [
        component
        for component in _components(
            document.get("components", []), "components"
        )
        if package_key(component.name) != skipped
    ]
    return sorted(components, key=lambda c: (package_key(c.name), c.version))


def read_lock(path: pathlib.Path) -> list[tuple[str, str]]:
    """Reads the packages of a uv lockfile.

    The project itself, which the lockfile gives the source ``.``, is left
    out.

    Args:
        path: The lockfile, ``uv.lock``.

    Returns:
        ``(name, version)`` of every other package, sorted, each once.

    Raises:
        LockError: If the file cannot be read or is not of that format.
    """
    try:
        document = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise LockError(f"cannot be read: {error}") from error
    packages = document.get("package")
    if not isinstance(packages, list):
        raise LockError("holds no [[package]] table: is it a uv lockfile?")
    locked = set()
    for number, package in enumerate(packages, start=1):
        if not isinstance(package, dict) or not _text(package.get("name")):
            raise LockError(f"package {number} has no name")
        source = package.get("source")
        if isinstance(source, dict) and "." in (
            source.get("editable"),
            source.get("virtual"),
        ):
            continue
        if not _text(package.get("version")):
            raise LockError(
                f"package {number} ({package['name']}) has no version"
            )
        locked.add((package["name"], package["version"]))
    return sorted(locked, key=lambda item: (package_key(item[0]), item))


@dataclasses.dataclass(frozen=True)
class Verdict:
    """The gate's finding for one component.

    Attributes:
        component: The component.
        licence: The licence worked out for it, if any.
        problem: Why it fails; ``None`` if it passes.
        exception: The named exception it relies on, if any.
        determination: The manual determination it relies on, if any.
    """

    component: Component
    licence: Expression | None
    problem: str | None
    exception: NamedException | None
    determination: Determination | None


def _acceptable(expression: Expression, allowed: frozenset[str]) -> bool:
    if isinstance(expression, str):
        return expression.casefold() in allowed
    results = [_acceptable(member, allowed) for member in expression.members]
    return any(results) if expression.operator == "OR" else all(results)


def relied_on(expression: Expression, allowed: frozenset[str]) -> Expression:
    """Narrows an acceptable expression to the licences relied on.

    Args:
        expression: An expression the policy accepts.
        allowed: The allowed identifiers, case-folded.

    Returns:
        The expression with each choice replaced by its first acceptable
        member.
    """
    if isinstance(expression, str):
        return expression
    if expression.operator == "OR":
        chosen = next(m for m in expression.members if _acceptable(m, allowed))
        return relied_on(chosen, allowed)
    members = [relied_on(member, allowed) for member in expression.members]
    return _join("AND", members)


def _not_allowed(expression: Expression, allowed: frozenset[str]) -> list[str]:
    # The identifiers that make an expression unacceptable.
    if _acceptable(expression, allowed):
        return []
    if isinstance(expression, str):
        return [expression]
    return [
        licence
        for member in expression.members
        for licence in _not_allowed(member, allowed)
    ]


def _quoted(values: Sequence[str]) -> str:
    return "; ".join(f'"{value}"' for value in values)


def _written(component: Component) -> str:
    return _quoted([value for _, value in component.declared])


def _outdated(component: Component, determination: Determination) -> str | None:
    # None if the determination was made for this release and for the
    # licence entries it has now; otherwise why it settles nothing.
    now = [value for _, value in component.declared]
    if determination.version == component.version and sorted(
        determination.declared
    ) == sorted(now):
        return None
    return (
        f"the manual determination of {determination.date.isoformat()} "
        f"settles {determination.name} {determination.version} declaring "
        f"{_quoted(determination.declared) or 'nothing'}, but the bill of "
        f"materials has {component.name} {component.version} declaring "
        f"{_quoted(now) or 'nothing'}: inspect this release and record the "
        "determination again (ADR 0004, rule 4)"
    )


def evaluate(component: Component, policy: Policy) -> Verdict:
    """Applies the policy to one component.

    Args:
        component: A component of the bill of materials.
        policy: The policy.

    Returns:
        The verdict; its ``problem`` is ``None`` if the component passes.
    """
    key = package_key(component.name)
    exception = policy.exceptions.get(key)
    determination: Determination | None = None
    known: dict[str, Expression] = {}
    unsettled: list[tuple[str, frozenset[str]]] = []
    unreadable = False
    for kind, value in component.declared:
        spelling = _spelling_key(value)
        if kind == "name" and spelling in policy.ambiguous:
            unsettled.append((value, policy.ambiguous[spelling]))
            continue
        if kind == "name":
            parsed = policy.spellings.get(spelling)
        else:
            parsed = parse_expression(value)
        if parsed is None:
            unreadable = True
        else:
            known.setdefault(_key(parsed), parsed)

    def verdict(licence: Expression | None, problem: str | None) -> Verdict:
        return Verdict(component, licence, problem, exception, determination)

    if known and unreadable:
        return verdict(
            None,
            f"the licence entries {_written(component)} cannot be read as "
            "one licence: an entry is not an SPDX expression and not in "
            "the policy's table of spellings",
        )
    if not known:
        determination = policy.determinations.get(key)
        if determination is None:
            stated = (
                f"the declared licence {_written(component)} is unknown or "
                "ambiguous"
                if component.declared
                else "no licence is declared"
            )
            return verdict(
                None,
                f"{stated}, and the policy records no manual determination "
                "for this package",
            )
        outdated = _outdated(component, determination)
        if outdated is not None:
            return verdict(None, outdated)
        known[_key(determination.licence)] = determination.licence
    licence = _join("AND", list(known.values()))
    return verdict(licence, _ruling(licence, unsettled, exception, policy))


def _ruling(
    licence: Expression,
    unsettled: Sequence[tuple[str, frozenset[str]]],
    exception: NamedException | None,
    policy: Policy,
) -> str | None:
    # Applies the rule to a licence that has been worked out: None if the
    # package passes, otherwise why it fails. `unsettled` holds the
    # ambiguous names its metadata gives, each with what it may denote.
    leaves = set(_leaves(licence))
    for name, members in unsettled:
        if leaves.isdisjoint(members):
            return f'{show(licence)} is not a licence that "{name}" can denote'
    if exception is not None:
        if _key(exception.licence) != _key(licence):
            return (
                f"the named exception records {show(exception.licence)} but "
                f"the licence is now {show(licence)}: the exception no "
                "longer matches and needs the owner's ruling again "
                "(ADR 0004, rule 10)"
            )
        return None
    refused = _not_allowed(licence, policy.allowed)
    if refused:
        return (
            f"licence {show(licence)} is outside the rule (not allowed: "
            f"{', '.join(refused)}) and the package has no named exception: "
            "stop and ask the owner (ADR 0004)"
        )
    return None


def _judge_absent(name: str, version: str, policy: Policy) -> Verdict:
    # The verdict for a locked package that the bill of materials does not
    # hold: only a manual determination for that version can speak for it.
    key = package_key(name)
    exception = policy.exceptions.get(key)
    determination = policy.determinations.get(key)
    absent = (
        "is locked but is not in the bill of materials, which describes one "
        "platform, "
    )
    if determination is None:
        return Verdict(
            Component(name, version, (), ""),
            None,
            f"{absent}so its licence has not been judged, and the policy "
            "records no manual determination for it: inspect it and record "
            "one (ADR 0004, rule 4)",
            exception,
            None,
        )
    declared = tuple(("name", value) for value in determination.declared)
    component = Component(name, version, declared, "")
    if determination.version != version:
        return Verdict(
            component,
            None,
            f"{absent}and the manual determination of "
            f"{determination.date.isoformat()} is for {determination.name} "
            f"{determination.version}: inspect this release and record the "
            "determination again (ADR 0004, rule 4)",
            exception,
            determination,
        )
    unsettled = [
        (value, policy.ambiguous[_spelling_key(value)])
        for value in determination.declared
        if _spelling_key(value) in policy.ambiguous
    ]
    problem = _ruling(determination.licence, unsettled, exception, policy)
    return Verdict(
        component, determination.licence, problem, exception, determination
    )


def judge_locked(
    locked: Sequence[tuple[str, str]],
    components: Sequence[Component],
    policy: Policy,
) -> list[Verdict]:
    """Judges the locked packages that the bill of materials does not hold.

    A bill of materials lists what is installed on the platform it was
    written on. A package that the lockfile holds for another platform, or
    in another version than the one installed, is not in it.

    Args:
        locked: ``(name, version)`` of every locked package.
        components: The components of the bill of materials.
        policy: The policy.

    Returns:
        One verdict for each locked package that is no component in that
        version. It passes only if the policy records a manual
        determination for that version and the licence so determined
        passes the rule.
    """
    present = {(package_key(item.name), item.version) for item in components}
    return [
        _judge_absent(name, version, policy)
        for name, version in locked
        if (package_key(name), version) not in present
    ]


def _problems(source: pathlib.Path, verdicts: Sequence[Verdict]) -> list[str]:
    return [
        f"{source}: {verdict.component.name} {verdict.component.version}: "
        f"{verdict.problem}"
        for verdict in verdicts
        if verdict.problem is not None
    ]


def report(verdicts: Sequence[Verdict], policy: Policy) -> list[str]:
    """Describes how a passing bill of materials passed.

    Args:
        verdicts: The verdicts for every component.
        policy: The policy.

    Returns:
        Lines naming the exceptions and determinations relied on, and the
        ones that matched nothing; the last are not failures.
    """
    present = {package_key(verdict.component.name) for verdict in verdicts}
    relied = sorted(
        f"{verdict.component.name} ({show(verdict.exception.licence)})"
        for verdict in verdicts
        if verdict.exception is not None
    )
    determined = sorted(
        f"{verdict.component.name} ({show(verdict.determination.licence)})"
        for verdict in verdicts
        if verdict.determination is not None
    )
    idle_exceptions = sorted(
        exception.name
        for key, exception in policy.exceptions.items()
        if key not in present
    )
    used = {
        package_key(verdict.determination.name)
        for verdict in verdicts
        if verdict.determination is not None
    }
    idle_determinations = sorted(
        determination.name
        for key, determination in policy.determinations.items()
        if key not in used
    )
    facts = (
        ("named exceptions relied on", relied),
        ("manual determinations relied on", determined),
        (
            "named exceptions matching no component (no failure)",
            idle_exceptions,
        ),
        ("manual determinations not needed (no failure)", idle_determinations),
    )
    return [
        f"licences: {label}: {', '.join(names) or 'none'}"
        for label, names in facts
    ]


def render_notices(verdicts: Sequence[Verdict], policy: Policy) -> str:
    """Writes the text of ``THIRD_PARTY_NOTICES.md``.

    Args:
        verdicts: The verdicts for every component, all passing.
        policy: The policy.

    Returns:
        The file's content. It depends on nothing but its arguments.

    Raises:
        ValueError: If a verdict is not a passing one.
    """
    lines = _NOTICES_HEADER.splitlines()
    for verdict in verdicts:
        component = verdict.component
        licence = verdict.licence
        if licence is None or verdict.problem is not None:
            raise ValueError(
                f"{component.name} fails the policy: no notices without a "
                "passing licence gate"
            )
        notes = []
        if verdict.exception is not None:
            notes.append(
                f"named exception: admitted for {verdict.exception.scope} "
                "use by the owner's ruling of "
                f"{verdict.exception.ruled.isoformat()}"
            )
        else:
            relied = relied_on(licence, policy.allowed)
            if _key(relied) != _key(licence):
                notes.append(f"relied on: {show(relied)}")
        if verdict.determination is not None:
            notes.append(
                "by manual determination of "
                f"{verdict.determination.date.isoformat()}; the package "
                f"metadata says {_written(component) or 'nothing'}"
            )
        suffix = f" ({'; '.join(notes)})" if notes else ""
        lines += [
            f"## {component.name} {component.version}".rstrip(),
            "",
            f"* Licence: {show(licence)}{suffix}",
            f"* Copyright notice: {component.notice or NO_COPYRIGHT}",
            "",
        ]
    return "\n".join(lines)


def _check_notices(committed: pathlib.Path, generated: str) -> list[str]:
    # Lines describing how the committed file differs; empty if it does not.
    try:
        current = committed.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return [f"{committed}: cannot be read: {error}"]
    if current == generated:
        return []
    difference = difflib.unified_diff(
        current.splitlines(),
        generated.splitlines(),
        fromfile=str(committed),
        tofile="generated from the bill of materials",
        lineterm="",
    )
    return [
        *difference,
        f"{committed}: out of date; regenerate it with "
        "python -m devtools.licences notices",
    ]


def main(argv: Sequence[str] | None = None) -> int:
    """Runs the licence gate or the notices generator.

    Args:
        argv: Command-line arguments; ``sys.argv[1:]`` if ``None``.

    Returns:
        0 on success, 1 if a component fails the policy or the committed
        notices are out of date, 2 if an input could not be read.
    """
    parser = argparse.ArgumentParser(
        prog="python -m devtools.licences",
        description=(
            "Check the licences in a CycloneDX bill of materials against "
            "the policy, or generate the third-party notices from it."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser(
        "check", help="fail on any licence outside the policy"
    )
    notices = commands.add_parser(
        "notices", help=f"write {NOTICES_FILE}, or check the committed copy"
    )
    for command in (check, notices):
        command.add_argument(
            "bom", type=pathlib.Path, help="CycloneDX bill of materials (JSON)"
        )
        command.add_argument(
            "--policy",
            type=pathlib.Path,
            default=pathlib.Path(POLICY_FILE),
            help=f"the policy file (default: {POLICY_FILE})",
        )
    check.add_argument(
        "--lock",
        type=pathlib.Path,
        metavar="FILE",
        help=(
            "also read the uv lockfile FILE and fail on a locked package "
            "that is not in the bill of materials and has no manual "
            "determination for its version"
        ),
    )
    target = notices.add_mutually_exclusive_group()
    target.add_argument(
        "--check",
        type=pathlib.Path,
        metavar="FILE",
        help="write nothing; fail if FILE differs from what would be written",
    )
    target.add_argument(
        "--output",
        type=pathlib.Path,
        default=pathlib.Path(NOTICES_FILE),
        metavar="FILE",
        help=f"where to write the notices (default: {NOTICES_FILE})",
    )
    arguments = parser.parse_args(argv)

    try:
        policy = load_policy(arguments.policy)
    except PolicyError as error:
        sys.stderr.write(f"licences: {arguments.policy}: {error}\n")
        return 2
    try:
        components = read_bom(arguments.bom)
    except BomError as error:
        sys.stderr.write(f"licences: {arguments.bom}: {error}\n")
        return 2
    verdicts = [evaluate(component, policy) for component in components]
    problems = _problems(arguments.bom, verdicts)
    # Only `check` has the option. Without it, `absent` stays empty and
    # the output is that of a run on the bill of materials alone.
    lock: pathlib.Path | None = vars(arguments).get("lock")
    absent: list[Verdict] = []
    if lock is not None:
        try:
            locked = read_lock(lock)
        except LockError as error:
            sys.stderr.write(f"licences: {lock}: {error}\n")
            return 2
        absent = judge_locked(locked, components, policy)
        problems += _problems(lock, absent)
    if problems:
        judged = "component(s)" + " and locked package(s)" * (lock is not None)
        sys.stdout.write("\n".join(problems) + "\n")
        sys.stdout.write(
            f"licences: {len(problems)} of {len(verdicts) + len(absent)} "
            f"{judged} fail {arguments.policy}\n"
        )
        return 1
    if arguments.command == "check":
        lines = report([*verdicts, *absent], policy)
        passing = f"{len(verdicts)} component(s)"
        if lock is not None:
            stood_in = ", ".join(
                f"{verdict.component.name} {verdict.component.version}"
                for verdict in absent
            )
            lines.append(
                "licences: locked packages outside the bill of materials, "
                f"judged by their manual determinations: {stood_in or 'none'}"
            )
            passing += (
                f" and {len(absent)} locked package(s) outside the bill of "
                "materials"
            )
        lines.append(f"licences: {passing} pass {arguments.policy}")
        sys.stdout.write("\n".join(lines) + "\n")
        return 0
    generated = render_notices(verdicts, policy)
    if arguments.check is None:
        arguments.output.write_text(generated, encoding="utf-8", newline="\n")
        sys.stdout.write(f"licences: wrote {arguments.output}\n")
        return 0
    stale = _check_notices(arguments.check, generated)
    if stale:
        sys.stdout.write("\n".join(stale) + "\n")
        return 1
    sys.stdout.write(f"licences: {arguments.check} is up to date\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
