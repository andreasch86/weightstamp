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

"""Tests for the licence gate and the notices generator."""

import datetime
import json
import pathlib
import runpy
import sys
from typing import Any

import pytest

from devtools import licences


BSD_NAME = "License :: OSI Approved :: BSD License"
APACHE_NAME = "License :: OSI Approved :: Apache Software License"
MPL_NAME = "License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)"
GPL_NAME = "License :: OSI Approved :: GNU General Public License (GPL)"

POLICY = f"""\
allowed = ["MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0"]

[spellings]
"MIT License" = "MIT"
"{MPL_NAME}" = "MPL-2.0"
"Dual licensed" = "Apache-2.0 OR BSD-3-Clause"

[ambiguous]
"{BSD_NAME}" = ["BSD-2-Clause", "BSD-3-Clause", "BSD-4-Clause"]
"{APACHE_NAME}" = ["Apache-1.1", "Apache-2.0"]

[[exceptions]]
name = "hypothesis"
licence = "MPL-2.0"
scope = "development"
reason = "property-based tests"
ruled = 2026-12-09

[[exceptions]]
name = "typing_extensions"
licence = "PSF-2.0"
scope = "runtime"
reason = "required by the upstream library"
ruled = 2026-12-09

[[exceptions]]
name = "sigstore-models"
licence = "MIT"
scope = "runtime"
reason = "required by the upstream library"
ruled = 2026-12-09

[[exceptions]]
name = "cffi"
licence = "MIT-0"
scope = "runtime"
reason = "required by cryptography"
ruled = 2026-12-09

[[exceptions]]
name = "mldsa"
licence = "CC0-1.0 OR 0BSD"
scope = "development"
reason = "the independent verifier"
ruled = 2026-12-13

[[determinations]]
name = "sigstore-models"
version = "0.0.8"
declared = []
licence = "MIT"
evidence = "the licence file in the wheel is the MIT licence"
date = 2026-12-09

[[determinations]]
name = "grimp"
version = "3.20"
declared = ["{BSD_NAME}"]
licence = "BSD-2-Clause"
evidence = "the licence file in the wheel"
date = 2026-12-13

[[determinations]]
name = "oddball"
version = "1.0"
declared = []
licence = "MIT"
evidence = "the licence file in the wheel"
date = 2026-12-13

[[determinations]]
name = "custom"
version = "1.0"
declared = ["Custom licence, see LICENSE"]
licence = "MIT"
evidence = "the licence file in the wheel"
date = 2026-12-13

[[determinations]]
name = "twofold"
version = "1.0"
declared = ["{APACHE_NAME}", "Apache 2.0"]
licence = "Apache-2.0"
evidence = "the licence file in the wheel"
date = 2026-12-13

[[determinations]]
name = "misjudged"
version = "1.0"
declared = ["{BSD_NAME}"]
licence = "MIT"
evidence = "the licence file in the wheel"
date = 2026-12-13

[[determinations]]
name = "copyleft"
version = "1.0"
declared = []
licence = "GPL-3.0-only"
evidence = "the licence file in the wheel"
date = 2026-12-13
"""

REPOSITORY = pathlib.Path(__file__).parents[2]


def ident(identifier: str) -> dict[str, Any]:
    """A licence entry holding an SPDX identifier."""
    return {"license": {"id": identifier, "acknowledgement": "declared"}}


def named(name: str) -> dict[str, Any]:
    """A licence entry holding a plain name."""
    return {"license": {"name": name}}


def expression(text: str) -> dict[str, Any]:
    """A licence entry holding an SPDX expression."""
    return {"expression": text, "acknowledgement": "declared"}


def component(
    name: str, *entries: dict[str, Any], version: str = "1.0", **more: Any
) -> dict[str, Any]:
    """A component as the bill-of-materials tool writes it."""
    return {
        "bom-ref": f"{name}=={version}",
        "type": "library",
        "name": name,
        "version": version,
        "licenses": list(entries),
        **more,
    }


def write_bom(
    directory: pathlib.Path,
    *components: dict[str, Any],
    root: str = "weightstamp",
) -> pathlib.Path:
    """Writes a CycloneDX file with the given components."""
    document = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.7",
        "metadata": {"component": {"name": root, "type": "application"}},
        "components": list(components),
    }
    path = directory / "sbom.cdx.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def write_lock(
    directory: pathlib.Path,
    *packages: tuple[str, str],
    project: str = 'editable = "."',
) -> pathlib.Path:
    """Writes a lockfile as uv does: the project, then the given packages."""
    tables = [
        "version = 1\nrevision = 5\n",
        '[[package]]\nname = "weightstamp"\nversion = "0.1.0.dev0"\n'
        f"source = {{ {project} }}\n",
    ]
    tables += [
        f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
        for name, version in packages
    ]
    path = directory / "uv.lock"
    path.write_text("\n".join(tables), encoding="utf-8")
    return path


@pytest.fixture
def policy_file(tmp_path: pathlib.Path) -> pathlib.Path:
    """The test policy, written to a file."""
    path = tmp_path / "licence-policy.toml"
    path.write_text(POLICY, encoding="utf-8")
    return path


@pytest.fixture
def policy(policy_file: pathlib.Path) -> licences.Policy:
    """The test policy, loaded."""
    return licences.load_policy(policy_file)


def judge(
    policy: licences.Policy,
    name: str,
    *entries: dict[str, Any],
    version: str = "1.0",
) -> licences.Verdict:
    """Reads one component as the gate would and applies the policy."""
    declared = tuple(
        entry for entry in map(licences._licence_entry, entries) if entry
    )
    assert len(declared) == len(entries)
    return licences.evaluate(
        licences.Component(name, version, declared, ""), policy
    )


# --- SPDX expressions ---


def test_a_single_identifier_parses_to_itself() -> None:
    """One licence is a plain string."""
    assert licences.parse_expression("MIT") == "MIT"
    assert licences.parse_expression("  Apache-2.0 ") == "Apache-2.0"


def test_or_and_and_parse_with_and_binding_tighter() -> None:
    """``A OR B AND C`` is a choice between A and the pair B, C."""
    assert licences.parse_expression("A OR B AND C") == licences.Compound(
        "OR", ("A", licences.Compound("AND", ("B", "C")))
    )
    assert licences.parse_expression("(A OR B) AND C") == licences.Compound(
        "AND", (licences.Compound("OR", ("A", "B")), "C")
    )


def test_with_makes_one_licence_of_a_licence_and_its_exception() -> None:
    """``X WITH Y`` is a single licence, different from ``X``."""
    parsed = licences.parse_expression("Apache-2.0  with LLVM-exception OR MIT")
    assert parsed == licences.Compound(
        "OR", ("Apache-2.0 WITH LLVM-exception", "MIT")
    )


def test_operators_are_read_in_either_case_and_nesting_is_flattened() -> None:
    """``a or (b or c)`` is one choice between three."""
    assert licences.parse_expression("A or (B or (C))") == licences.Compound(
        "OR", ("A", "B", "C")
    )


@pytest.mark.parametrize(
    "text",
    [
        "MIT",
        "Apache-2.0 OR BSD-3-Clause",
        "MIT AND Apache-2.0 AND BSD-2-Clause",
        "(MIT OR GPL-3.0-only) AND Apache-2.0",
        "MIT OR (Apache-2.0 AND BSD-3-Clause)",
        "GPL-2.0-only WITH Classpath-exception-2.0 OR MIT",
    ],
)
def test_show_writes_back_what_was_parsed(text: str) -> None:
    """Showing a parsed expression gives SPDX syntax again."""
    parsed = licences.parse_expression(text)
    assert parsed is not None
    assert licences.show(parsed) == text


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("", id="empty"),
        pytest.param("MIT OR", id="dangling OR"),
        pytest.param("AND MIT", id="leading AND"),
        pytest.param("MIT AND AND BSD-3-Clause", id="doubled operator"),
        pytest.param("(MIT", id="unclosed bracket"),
        pytest.param("MIT)", id="stray closing bracket"),
        pytest.param("()", id="empty brackets"),
        pytest.param("(MIT BSD-3-Clause)", id="no operator inside brackets"),
        pytest.param("MIT BSD-3-Clause", id="two licences, no operator"),
        pytest.param("MIT, BSD-3-Clause", id="comma"),
        pytest.param("MIT WITH", id="WITH without an exception"),
        pytest.param("MIT WITH (x)", id="WITH and a bracket"),
        pytest.param("MIT WITH OR", id="WITH and an operator"),
        pytest.param("MIT License", id="a plain name"),
        pytest.param("GPL v2+ / MIT", id="free text"),
    ],
)
def test_text_that_is_not_an_expression_is_refused(text: str) -> None:
    """Anything that is not SPDX syntax parses to nothing."""
    assert licences.parse_expression(text) is None


def test_package_names_are_normalised() -> None:
    """Case and the separators ``-``, ``_`` and ``.`` do not matter."""
    assert licences.package_key("typing_extensions") == "typing-extensions"
    assert licences.package_key("Typing.Extensions") == "typing-extensions"
    assert licences.package_key("a-_.b") == "a-b"


# --- the policy file ---


def test_the_policy_loads(policy: licences.Policy) -> None:
    """Every part of the file is read into the policy."""
    assert policy.allowed == {
        "mit",
        "bsd-2-clause",
        "bsd-3-clause",
        "apache-2.0",
    }
    assert policy.spellings["mit license"] == "MIT"
    assert policy.spellings["dual licensed"] == licences.Compound(
        "OR", ("Apache-2.0", "BSD-3-Clause")
    )
    assert policy.ambiguous[BSD_NAME.casefold()] == {
        "bsd-2-clause",
        "bsd-3-clause",
        "bsd-4-clause",
    }
    assert policy.exceptions["typing-extensions"] == licences.NamedException(
        name="typing_extensions",
        licence="PSF-2.0",
        scope="runtime",
        reason="required by the upstream library",
        ruled=datetime.date(2026, 12, 9),
    )
    assert policy.determinations["grimp"] == licences.Determination(
        name="grimp",
        version="3.20",
        declared=(BSD_NAME,),
        licence="BSD-2-Clause",
        evidence="the licence file in the wheel",
        date=datetime.date(2026, 12, 13),
    )


def test_a_policy_needs_only_the_allowed_list(tmp_path: pathlib.Path) -> None:
    """The tables and lists are optional; the rule is not."""
    path = tmp_path / "policy.toml"
    path.write_text('allowed = ["MIT"]\n', encoding="utf-8")
    assert licences.load_policy(path) == licences.Policy(
        allowed=frozenset({"mit"}),
        spellings={},
        ambiguous={},
        exceptions={},
        determinations={},
    )


EXCEPTION = """
[[exceptions]]
name = "pkg"
licence = "ISC"
scope = "runtime"
reason = "needed"
ruled = 2026-12-09
"""

DETERMINATION = """
[[determinations]]
name = "pkg"
version = "1.0"
declared = ["MIT licence"]
licence = "MIT"
evidence = "the licence file"
date = 2026-12-09
"""


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param("allowed = [", "cannot be read", id="not TOML"),
        pytest.param(
            'allowed = ["MIT"]\nallow = 1\nzeta = 2\n',
            "unknown top-level key(s): allow, zeta",
            id="unknown keys",
        ),
        pytest.param("[spellings]\n", "allowed must be", id="no allowed list"),
        pytest.param("allowed = []\n", "allowed must be", id="empty allowed"),
        pytest.param('allowed = "MIT"\n', "allowed must be", id="allowed text"),
        pytest.param("allowed = [1]\n", "allowed must be", id="allowed number"),
        pytest.param(
            'allowed = ["MIT OR ISC"]\n', "allowed must be", id="allowed choice"
        ),
        pytest.param(
            'allowed = ["MIT"]\nspellings = 1\n',
            "spellings must be a table",
            id="spellings not a table",
        ),
        pytest.param(
            'allowed = ["MIT"]\n[spellings]\n"MIT License" = "MIT or"\n',
            "spellings: 'MIT License' is not an SPDX expression",
            id="spelling not an expression",
        ),
        pytest.param(
            'allowed = ["MIT"]\n[spellings]\n"MIT License" = 1\n',
            "spellings: 'MIT License' is not an SPDX expression",
            id="spelling not text",
        ),
        pytest.param(
            'allowed = ["MIT"]\nambiguous = []\n',
            "ambiguous must be a table",
            id="ambiguous not a table",
        ),
        pytest.param(
            'allowed = ["MIT"]\n[ambiguous]\n"BSD" = "BSD-3-Clause"\n',
            "ambiguous: 'BSD' needs a non-empty list",
            id="ambiguous not a list",
        ),
        pytest.param(
            'allowed = ["MIT"]\n[ambiguous]\n"BSD" = []\n',
            "ambiguous: 'BSD' needs a non-empty list",
            id="ambiguous empty",
        ),
        pytest.param(
            'allowed = ["MIT"]\n[ambiguous]\n"BSD" = [1]\n',
            "ambiguous: 'BSD' needs a non-empty list",
            id="ambiguous number",
        ),
        pytest.param(
            'allowed = ["MIT"]\n[spellings]\n"BSD  licence" = "MIT"\n'
            '[ambiguous]\n"bsd Licence" = ["MIT"]\n',
            "'bsd Licence' is in both spellings and ambiguous",
            id="in both tables",
        ),
        pytest.param(
            'allowed = ["MIT"]\nexceptions = "x"\n',
            "exceptions must be a list of [[exceptions]] tables",
            id="exceptions not a list",
        ),
        pytest.param(
            'allowed = ["MIT"]\nexceptions = [1]\n',
            "exceptions entry 1 needs exactly the keys name, licence, scope, "
            "reason, ruled",
            id="exception not a table",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + EXCEPTION.replace('reason = "needed"\n', ""),
            "exceptions entry 1 needs exactly the keys",
            id="exception missing a key",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + EXCEPTION + 'note = "x"\n',
            "exceptions entry 1 needs exactly the keys",
            id="exception extra key",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + EXCEPTION.replace('"needed"', '" "'),
            "exceptions entry 1: name, licence, scope, reason must each be "
            "non-empty text",
            id="exception blank reason",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + EXCEPTION.replace('"ISC"', "1"),
            "must each be non-empty text",
            id="exception licence not text",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + EXCEPTION.replace("2026-12-09", '"2026-12-09"'),
            "exceptions entry 1: ruled must be a date, YYYY-MM-DD",
            id="exception date as text",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + EXCEPTION.replace("2026-12-09", "2026-12-09T10:00:00"),
            "exceptions entry 1: ruled must be a date, YYYY-MM-DD",
            id="exception date with a time",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + EXCEPTION + EXCEPTION.replace("pkg", "PKG"),
            "exceptions entry 2: PKG is listed twice",
            id="exception listed twice",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + EXCEPTION.replace("runtime", "test"),
            "exception for pkg: scope must be one of runtime, development",
            id="exception unknown scope",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + EXCEPTION.replace("ISC", "ISC licence"),
            "exception for pkg: licence is not an SPDX expression",
            id="exception licence not an expression",
        ),
        pytest.param(
            'allowed = ["MIT"]\ndeterminations = 1\n',
            "determinations must be a list of [[determinations]] tables",
            id="determinations not a list",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + DETERMINATION.replace("evidence", "proof"),
            "determinations entry 1 needs exactly the keys name, version, "
            "declared, licence, evidence, date",
            id="determination wrong key",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + DETERMINATION.replace('version = "1.0"\n', ""),
            "determinations entry 1 needs exactly the keys",
            id="determination without a version",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + DETERMINATION.replace('"1.0"', '" "'),
            "determinations entry 1: name, version, licence, evidence must "
            "each be non-empty text",
            id="determination blank version",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + DETERMINATION.replace('declared = ["MIT licence"]\n', ""),
            "determinations entry 1 needs exactly the keys",
            id="determination without what was declared",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + DETERMINATION.replace('["MIT licence"]', '"MIT licence"'),
            "determinations entry 1: declared must be a list of the licence "
            "entries the bill of materials gives, each non-empty text; an "
            "empty list if it gives none",
            id="determination declared not a list",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + DETERMINATION.replace('["MIT licence"]', '["MIT licence", 1]'),
            "determinations entry 1: declared must be a list",
            id="determination declared holds a number",
        ),
        pytest.param(
            'allowed = ["MIT"]\n'
            + DETERMINATION.replace('["MIT licence"]', '[" "]'),
            "determinations entry 1: declared must be a list",
            id="determination declared holds blank text",
        ),
        pytest.param(
            'allowed = ["MIT"]\n' + DETERMINATION.replace('"MIT"', '"MIT!"'),
            "determination for pkg: licence is not an SPDX expression",
            id="determination licence not an expression",
        ),
    ],
)
def test_a_malformed_policy_is_refused(
    tmp_path: pathlib.Path, content: str, message: str
) -> None:
    """Each departure from the file's shape is an error that names it."""
    path = tmp_path / "policy.toml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(licences.PolicyError) as raised:
        licences.load_policy(path)
    assert message in str(raised.value)


def test_a_missing_policy_is_refused(tmp_path: pathlib.Path) -> None:
    """Without a policy there is no gate."""
    with pytest.raises(licences.PolicyError, match="cannot be read"):
        licences.load_policy(tmp_path / "missing.toml")


# --- reading the bill of materials ---


def test_components_are_read_and_sorted(tmp_path: pathlib.Path) -> None:
    """Name, version, licence entries and copyright notice are taken."""
    bom = write_bom(
        tmp_path,
        component("zlib-ng", ident("Zlib"), version="2.0"),
        component(
            "Attrs", expression("MIT"), copyright="Copyright (c)\n  2015 H."
        ),
        component("attrs", named("MIT License"), ident("MIT"), version="0.9"),
        {"name": "bare"},
    )
    assert licences.read_bom(bom) == [
        licences.Component(
            "attrs", "0.9", (("name", "MIT License"), ("id", "MIT")), ""
        ),
        licences.Component(
            "Attrs", "1.0", (("expression", "MIT"),), "Copyright (c) 2015 H."
        ),
        licences.Component("bare", "", (), ""),
        licences.Component("zlib-ng", "2.0", (("id", "Zlib"),), ""),
    ]


def test_the_root_component_is_skipped(tmp_path: pathlib.Path) -> None:
    """The project itself is never judged, however its name is spelt."""
    bom = write_bom(
        tmp_path,
        component("Weight_Stamp", ident("GPL-3.0-only")),
        component("attrs", ident("MIT")),
        root="weight-stamp",
    )
    assert [item.name for item in licences.read_bom(bom)] == ["attrs"]


@pytest.mark.parametrize(
    "metadata",
    [
        pytest.param(None, id="no metadata"),
        pytest.param({}, id="no root component"),
        pytest.param({"component": {"type": "application"}}, id="unnamed root"),
        pytest.param({"component": "weightstamp"}, id="root not an object"),
    ],
)
def test_without_a_named_root_nothing_is_skipped(
    tmp_path: pathlib.Path, metadata: object
) -> None:
    """Only a root component with a name leaves anything out."""
    document = {
        "bomFormat": "CycloneDX",
        "metadata": metadata,
        "components": [component("weightstamp", ident("MIT"))],
    }
    path = tmp_path / "sbom.cdx.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    assert [item.name for item in licences.read_bom(path)] == ["weightstamp"]


def test_nested_components_are_read(tmp_path: pathlib.Path) -> None:
    """A component inside a component is a component."""
    inner = component("inner", ident("ISC"))
    bom = write_bom(
        tmp_path, component("outer", ident("MIT"), components=[inner])
    )
    assert [item.name for item in licences.read_bom(bom)] == ["inner", "outer"]


def test_a_bill_of_materials_without_components_is_empty(
    tmp_path: pathlib.Path,
) -> None:
    """No ``components`` key means no components."""
    path = tmp_path / "sbom.cdx.json"
    path.write_text('{"bomFormat": "CycloneDX"}', encoding="utf-8")
    assert licences.read_bom(path) == []


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param("{", "cannot be read", id="not JSON"),
        pytest.param("[]", "is not a CycloneDX", id="not an object"),
        pytest.param('{"bomFormat": "SPDX"}', "is not a CycloneDX", id="SPDX"),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": {}}',
            "components is not a list",
            id="components not a list",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": ["x"]}',
            "components[1] is not a component with a name",
            id="component not an object",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": [{"name": 1}]}',
            "components[1] is not a component with a name",
            id="component without a name",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": '
            '[{"name": "a", "licenses": "MIT"}]}',
            "components[1] (a): licenses is not a list",
            id="licences not a list",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": '
            '[{"name": "a", "licenses": ["MIT"]}]}',
            "components[1] (a): a licence entry is neither",
            id="licence entry not an object",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": '
            '[{"name": "a", "licenses": [{"license": {"url": "x"}}]}]}',
            "components[1] (a): a licence entry is neither",
            id="licence without id or name",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": '
            '[{"name": "a", "licenses": [{"license": {"id": " "}}]}]}',
            "components[1] (a): a licence entry is neither",
            id="blank identifier",
        ),
        pytest.param(
            '{"bomFormat": "CycloneDX", "components": '
            '[{"name": "a", "components": [{"name": "b"}, {}]}]}',
            "components[1].components[2] is not a component with a name",
            id="bad nested component",
        ),
    ],
)
def test_a_malformed_bill_of_materials_is_refused(
    tmp_path: pathlib.Path, content: str, message: str
) -> None:
    """A file that is not CycloneDX JSON of the expected shape is an error."""
    path = tmp_path / "sbom.cdx.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(licences.BomError) as raised:
        licences.read_bom(path)
    assert message in str(raised.value)


def test_a_missing_bill_of_materials_is_refused(tmp_path: pathlib.Path) -> None:
    """Without a bill of materials there is nothing to gate on."""
    with pytest.raises(licences.BomError, match="cannot be read"):
        licences.read_bom(tmp_path / "missing.json")


def test_an_expression_entry_is_preferred_to_a_licence_entry() -> None:
    """One entry gives one statement, the expression first."""
    entry = {"expression": "MIT", "license": {"id": "ISC"}}
    assert licences._licence_entry(entry) == ("expression", "MIT")
    assert licences._licence_entry({"license": {"id": "ISC", "name": "x"}}) == (
        "id",
        "ISC",
    )


# --- the gate ---


@pytest.mark.parametrize(
    "identifier", ["MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "mit"]
)
def test_an_allowed_licence_passes(
    policy: licences.Policy, identifier: str
) -> None:
    """Each of the four licences passes, in any letter case."""
    verdict = judge(policy, "pkg", ident(identifier))
    assert verdict.problem is None
    assert verdict.licence == identifier
    assert verdict.exception is None
    assert verdict.determination is None


@pytest.mark.parametrize(
    "identifier",
    [
        "GPL-3.0-only",
        "MPL-2.0",
        "ISC",
        "0BSD",
        "BSD-4-Clause",
        "Apache-2.0+",
        "Apache-2.0 WITH LLVM-exception",
        "LicenseRef-Proprietary",
    ],
)
def test_a_licence_outside_the_rule_fails(
    policy: licences.Policy, identifier: str
) -> None:
    """Anything but the four fails and tells the reader to stop and ask."""
    verdict = judge(policy, "pkg", expression(identifier))
    assert verdict.problem == (
        f"licence {identifier} is outside the rule (not allowed: {identifier}) "
        "and the package has no named exception: stop and ask the owner "
        "(ADR 0004)"
    )


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("Apache-2.0 OR BSD-3-Clause", id="both allowed"),
        pytest.param("GPL-2.0-only OR MIT", id="second allowed"),
        pytest.param(
            "MIT OR GPL-2.0-only OR LGPL-2.1-only", id="first of three"
        ),
        pytest.param("MIT AND Apache-2.0", id="AND, both allowed"),
        pytest.param(
            "(MIT OR GPL-3.0-only) AND BSD-2-Clause", id="OR inside AND"
        ),
        pytest.param(
            "GPL-3.0-only OR (MIT AND Apache-2.0)", id="AND inside OR"
        ),
    ],
)
def test_a_dual_licence_with_an_acceptable_choice_passes(
    policy: licences.Policy, text: str
) -> None:
    """``OR`` needs one acceptable member; ``AND`` needs all of them."""
    verdict = judge(policy, "pkg", expression(text))
    assert verdict.problem is None
    assert verdict.licence == licences.parse_expression(text)


@pytest.mark.parametrize(
    ("text", "refused"),
    [
        pytest.param(
            "GPL-2.0-only OR LGPL-2.1-only",
            "GPL-2.0-only, LGPL-2.1-only",
            id="OR, none allowed",
        ),
        pytest.param(
            "MIT AND GPL-3.0-only", "GPL-3.0-only", id="AND, one refused"
        ),
        pytest.param(
            "MPL-2.0 AND MIT AND ISC", "MPL-2.0, ISC", id="AND, two refused"
        ),
        pytest.param(
            "MIT AND (GPL-2.0-only OR LGPL-2.1-only)",
            "GPL-2.0-only, LGPL-2.1-only",
            id="refused OR inside AND",
        ),
        pytest.param(
            "(MIT AND ISC) OR (Apache-2.0 AND MPL-2.0)",
            "ISC, MPL-2.0",
            id="every choice has a refused part",
        ),
    ],
)
def test_a_dual_licence_without_an_acceptable_choice_fails(
    policy: licences.Policy, text: str, refused: str
) -> None:
    """The message names exactly the licences that stand in the way."""
    verdict = judge(policy, "pkg", expression(text))
    assert verdict.problem is not None
    assert f"licence {text} is outside the rule" in verdict.problem
    assert f"(not allowed: {refused})" in verdict.problem


def test_a_plain_name_is_read_through_the_table_of_spellings(
    policy: licences.Policy,
) -> None:
    """A listed spelling means its licence; case and spacing do not matter."""
    assert judge(policy, "pkg", named("MIT License")).licence == "MIT"
    assert judge(policy, "pkg", named("mit   LICENSE")).problem is None
    dual = judge(policy, "pkg", named("Dual licensed"))
    assert dual.problem is None
    assert dual.licence == licences.Compound(
        "OR", ("Apache-2.0", "BSD-3-Clause")
    )


def test_an_identifier_given_as_a_name_is_not_trusted(
    policy: licences.Policy,
) -> None:
    """A plain name counts only if the table lists it, even ``MIT``."""
    verdict = judge(policy, "pkg", named("MIT"))
    assert verdict.problem == (
        'the declared licence "MIT" is unknown or ambiguous, and the policy '
        "records no manual determination for this package"
    )


def test_a_missing_licence_fails(policy: licences.Policy) -> None:
    """A component that declares nothing fails."""
    verdict = judge(policy, "pkg")
    assert verdict.licence is None
    assert verdict.problem == (
        "no licence is declared, and the policy records no manual "
        "determination for this package"
    )


def test_a_missing_licence_passes_with_a_manual_determination(
    policy: licences.Policy,
) -> None:
    """A recorded determination for that exact package fills the gap."""
    verdict = judge(policy, "oddball")
    assert verdict.problem is None
    assert verdict.licence == "MIT"
    assert verdict.determination == policy.determinations["oddball"]
    assert judge(policy, "Odd_Ball").problem is not None


def test_an_unknown_licence_fails_without_a_determination(
    policy: licences.Policy,
) -> None:
    """Free text that the table does not list is unknown."""
    verdict = judge(policy, "pkg", named("Custom licence, see LICENSE"))
    assert verdict.problem == (
        'the declared licence "Custom licence, see LICENSE" is unknown or '
        "ambiguous, and the policy records no manual determination for this "
        "package"
    )
    broken = judge(policy, "pkg", expression("MIT OR"))
    assert broken.problem is not None
    assert '"MIT OR" is unknown or ambiguous' in broken.problem


def test_an_unknown_licence_passes_with_a_manual_determination(
    policy: licences.Policy,
) -> None:
    """A determination also settles text that cannot be read."""
    verdict = judge(policy, "custom", named("Custom licence, see LICENSE"))
    assert verdict.problem is None
    assert verdict.licence == "MIT"
    assert verdict.determination == policy.determinations["custom"]


def test_a_determination_does_not_make_a_licence_acceptable(
    policy: licences.Policy,
) -> None:
    """A determination says what the licence is; the rule still applies."""
    verdict = judge(policy, "copyleft")
    assert verdict.determination is not None
    assert verdict.problem is not None
    assert "licence GPL-3.0-only is outside the rule" in verdict.problem


def test_an_ambiguous_bsd_fails_without_a_determination(
    policy: licences.Policy,
) -> None:
    """The classifier "BSD License" does not say which BSD licence."""
    verdict = judge(policy, "pkg", named(BSD_NAME))
    assert verdict.problem == (
        f'the declared licence "{BSD_NAME}" is unknown or ambiguous, and '
        "the policy records no manual determination for this package"
    )


def test_an_ambiguous_bsd_passes_with_a_determination(
    policy: licences.Policy,
) -> None:
    """A determination that names one of the possible licences settles it."""
    verdict = judge(policy, "grimp", named(BSD_NAME), version="3.20")
    assert verdict.problem is None
    assert verdict.licence == "BSD-2-Clause"
    assert verdict.determination == policy.determinations["grimp"]


def test_a_determination_must_be_a_licence_the_name_can_denote(
    policy: licences.Policy,
) -> None:
    """A determination cannot contradict the metadata it was made for."""
    verdict = judge(policy, "misjudged", named(BSD_NAME))
    assert verdict.problem == (
        f'MIT is not a licence that "{BSD_NAME}" can denote'
    )


def test_a_determination_settles_only_the_release_it_was_made_for(
    policy: licences.Policy,
) -> None:
    """Another version is another licence file: it has to be read again."""
    verdict = judge(policy, "grimp", named(BSD_NAME), version="4.0")
    assert verdict.licence is None
    assert verdict.problem == (
        "the manual determination of 2026-12-13 settles grimp 3.20 "
        f'declaring "{BSD_NAME}", but the bill of materials has grimp 4.0 '
        f'declaring "{BSD_NAME}": inspect this release and record the '
        "determination again (ADR 0004, rule 4)"
    )


@pytest.mark.parametrize(
    ("entries", "now"),
    [
        pytest.param([named(GPL_NAME)], f'"{GPL_NAME}"', id="another name"),
        pytest.param(
            [named(BSD_NAME), named("License :: Other/Proprietary License")],
            f'"{BSD_NAME}"; "License :: Other/Proprietary License"',
            id="one entry more",
        ),
        pytest.param([named(APACHE_NAME)], f'"{APACHE_NAME}"', id="a family"),
        pytest.param([], "nothing", id="nothing any more"),
    ],
)
def test_a_determination_settles_only_what_it_records_as_declared(
    policy: licences.Policy, entries: list[dict[str, Any]], now: str
) -> None:
    """A determination is no answer to metadata nobody inspected.

    If the package declares anything but what the determination records,
    the old conclusion does not carry over, whatever the new text says.
    """
    verdict = judge(policy, "grimp", *entries, version="3.20")
    assert verdict.licence is None
    assert verdict.problem == (
        "the manual determination of 2026-12-13 settles grimp 3.20 "
        f'declaring "{BSD_NAME}", but the bill of materials has grimp 3.20 '
        f"declaring {now}: inspect this release and record the determination "
        "again (ADR 0004, rule 4)"
    )


def test_a_determination_for_blank_metadata_covers_only_blank_metadata(
    policy: licences.Policy,
) -> None:
    """Recorded as declaring nothing, it does not settle later free text."""
    verdict = judge(policy, "oddball", named("Custom licence, see LICENSE"))
    assert verdict.problem is not None
    assert verdict.problem.startswith(
        "the manual determination of 2026-12-13 settles oddball 1.0 "
        "declaring nothing, but the bill of materials has oddball 1.0 "
        'declaring "Custom licence, see LICENSE"'
    )


def test_the_order_of_the_declared_entries_does_not_matter(
    policy: licences.Policy,
) -> None:
    """The same entries in another order are the same metadata."""
    entries = [named("Apache 2.0"), named(APACHE_NAME)]
    assert judge(policy, "twofold", *entries).problem is None
    assert judge(policy, "twofold", *entries[::-1]).problem is None
    assert judge(policy, "twofold", entries[0]).problem is not None


def test_an_ambiguous_name_beside_a_specific_identifier_is_settled(
    policy: licences.Policy,
) -> None:
    """The identifier says which licence the family name stands for."""
    verdict = judge(policy, "webcolors", ident("BSD-3-Clause"), named(BSD_NAME))
    assert verdict.problem is None
    assert verdict.licence == "BSD-3-Clause"
    assert verdict.determination is None
    dual = judge(
        policy,
        "cryptography",
        expression("Apache-2.0 OR BSD-3-Clause"),
        named(APACHE_NAME),
        named(BSD_NAME),
    )
    assert dual.problem is None


def test_an_ambiguous_name_beside_another_family_fails(
    policy: licences.Policy,
) -> None:
    """An identifier outside the family leaves the name unsettled."""
    verdict = judge(policy, "pkg", ident("MIT"), named(BSD_NAME))
    assert verdict.problem == (
        f'MIT is not a licence that "{BSD_NAME}" can denote'
    )


def test_an_ambiguous_name_can_settle_on_a_refused_licence(
    policy: licences.Policy,
) -> None:
    """Settling which licence it is does not make it allowed."""
    verdict = judge(policy, "pkg", ident("BSD-4-Clause"), named(BSD_NAME))
    assert verdict.problem is not None
    assert "licence BSD-4-Clause is outside the rule" in verdict.problem


def test_the_same_licence_stated_twice_counts_once(
    policy: licences.Policy,
) -> None:
    """An identifier and a spelling of the same licence are one licence."""
    verdict = judge(policy, "pkg", ident("MIT"), named("MIT License"))
    assert verdict.licence == "MIT"
    assert verdict.problem is None


def test_two_different_licences_must_both_be_acceptable(
    policy: licences.Policy,
) -> None:
    """Separate entries are read as a combination, not as a choice."""
    both = judge(policy, "pkg", ident("MIT"), ident("Apache-2.0"))
    assert both.licence == licences.Compound("AND", ("MIT", "Apache-2.0"))
    assert both.problem is None
    mixed = judge(policy, "pkg", ident("MIT"), ident("GPL-3.0-only"))
    assert mixed.problem is not None
    assert "(not allowed: GPL-3.0-only)" in mixed.problem


def test_a_known_licence_beside_unreadable_text_fails(
    policy: licences.Policy,
) -> None:
    """An entry nobody can read is not ignored, and not overridden."""
    verdict = judge(policy, "oddball", ident("MIT"), named("see LICENSE.txt"))
    assert verdict.licence is None
    assert verdict.determination is None
    assert verdict.problem == (
        'the licence entries "MIT"; "see LICENSE.txt" cannot be read as one '
        "licence: an entry is not an SPDX expression and not in the policy's "
        "table of spellings"
    )


def test_a_named_exception_passes_while_its_licence_matches(
    policy: licences.Policy,
) -> None:
    """The exception covers the package under the licence it records."""
    verdict = judge(policy, "hypothesis", ident("MPL-2.0"))
    assert verdict.problem is None
    assert verdict.exception == policy.exceptions["hypothesis"]
    spelled = judge(policy, "Hypothesis", ident("mpl-2.0"), named(MPL_NAME))
    assert spelled.problem is None
    assert spelled.exception is not None
    assert judge(policy, "Typing.Extensions", ident("PSF-2.0")).problem is None


def test_an_exception_matches_a_choice_in_any_order(
    policy: licences.Policy,
) -> None:
    """``A OR B`` and ``B OR A`` are the same licence terms."""
    assert judge(policy, "mldsa", expression("0BSD OR CC0-1.0")).problem is None
    assert judge(policy, "mldsa", expression("cc0-1.0 or 0bsd")).problem is None
    assert judge(policy, "mldsa", expression("CC0-1.0 AND 0BSD")).problem


def test_a_named_exception_covers_only_its_own_package(
    policy: licences.Policy,
) -> None:
    """Another package under the same licence is not covered."""
    verdict = judge(policy, "pathspec", ident("MPL-2.0"))
    assert verdict.exception is None
    assert verdict.problem is not None
    assert "has no named exception" in verdict.problem


@pytest.mark.parametrize("now", ["Apache-2.0", "MPL-1.1", "MPL-2.0 OR MIT"])
def test_an_exception_whose_licence_no_longer_matches_fails(
    policy: licences.Policy, now: str
) -> None:
    """A changed licence sends the exception back to the owner.

    That holds even if the new licence would be allowed on its own.
    """
    verdict = judge(policy, "hypothesis", expression(now))
    assert verdict.problem == (
        f"the named exception records MPL-2.0 but the licence is now {now}: "
        "the exception no longer matches and needs the owner's ruling again "
        "(ADR 0004, rule 10)"
    )


def test_an_exception_does_not_excuse_a_missing_licence(
    policy: licences.Policy,
) -> None:
    """An exception cannot be compared with a licence that is not there."""
    verdict = judge(policy, "cffi")
    assert verdict.problem is not None
    assert verdict.problem.startswith("no licence is declared")


def test_an_exception_and_a_determination_work_together(
    policy: licences.Policy,
) -> None:
    """Blank metadata, a recorded determination and a matching exception."""
    verdict = judge(policy, "sigstore-models", version="0.0.8")
    assert verdict.problem is None
    assert verdict.licence == "MIT"
    assert verdict.exception == policy.exceptions["sigstore-models"]
    assert verdict.determination == policy.determinations["sigstore-models"]


def test_a_determination_is_not_used_once_the_metadata_speaks(
    policy: licences.Policy,
) -> None:
    """What the bill of materials says wins over an older determination."""
    verdict = judge(policy, "grimp", ident("GPL-3.0-only"))
    assert verdict.determination is None
    assert verdict.problem is not None
    assert "licence GPL-3.0-only is outside the rule" in verdict.problem


def test_the_report_names_what_was_relied_on_and_what_was_idle(
    policy: licences.Policy,
) -> None:
    """Idle exceptions and determinations are reported, not failed."""
    verdicts = [
        judge(policy, "attrs", ident("MIT")),
        judge(policy, "grimp", named(BSD_NAME), version="3.20"),
        judge(policy, "hypothesis", ident("MPL-2.0")),
        judge(policy, "Typing_Extensions", ident("PSF-2.0")),
    ]
    assert licences.report(verdicts, policy) == [
        "licences: named exceptions relied on: Typing_Extensions (PSF-2.0), "
        "hypothesis (MPL-2.0)",
        "licences: manual determinations relied on: grimp (BSD-2-Clause)",
        "licences: named exceptions matching no component (no failure): cffi, "
        "mldsa, sigstore-models",
        "licences: manual determinations not needed (no failure): copyleft, "
        "custom, misjudged, oddball, sigstore-models, twofold",
    ]


def test_the_report_says_none_where_there_is_nothing(
    tmp_path: pathlib.Path,
) -> None:
    """An empty policy and an empty environment still report."""
    path = tmp_path / "policy.toml"
    path.write_text('allowed = ["MIT"]\n', encoding="utf-8")
    assert licences.report([], licences.load_policy(path)) == [
        "licences: named exceptions relied on: none",
        "licences: manual determinations relied on: none",
        "licences: named exceptions matching no component (no failure): none",
        "licences: manual determinations not needed (no failure): none",
    ]


# --- the command line: check ---


def test_check_passes_and_reports(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exit status 0, the report and a count."""
    bom = write_bom(
        tmp_path,
        component("attrs", ident("MIT")),
        component("hypothesis", ident("MPL-2.0")),
        component("weightstamp", ident("GPL-3.0-only")),
    )
    status = licences.main(["check", str(bom), "--policy", str(policy_file)])
    assert status == 0
    output = capsys.readouterr().out.splitlines()
    assert output[0] == (
        "licences: named exceptions relied on: hypothesis (MPL-2.0)"
    )
    assert output[-1] == f"licences: 2 component(s) pass {policy_file}"


def test_check_fails_and_names_file_component_and_reason(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exit status 1; every failing component is listed."""
    bom = write_bom(
        tmp_path,
        component("attrs", ident("MIT")),
        component("readline", ident("GPL-3.0-only"), version="8.2"),
        component("mystery", version="0.1"),
    )
    status = licences.main(["check", str(bom), "--policy", str(policy_file)])
    assert status == 1
    assert capsys.readouterr().out.splitlines() == [
        f"{bom}: mystery 0.1: no licence is declared, and the policy records "
        "no manual determination for this package",
        f"{bom}: readline 8.2: licence GPL-3.0-only is outside the rule (not "
        "allowed: GPL-3.0-only) and the package has no named exception: stop "
        "and ask the owner (ADR 0004)",
        f"licences: 2 of 3 component(s) fail {policy_file}",
    ]


def test_check_uses_the_policy_in_the_current_directory_by_default(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``--policy`` defaults to ``licence-policy.toml``."""
    write_bom(tmp_path, component("attrs", ident("MIT")))
    monkeypatch.chdir(tmp_path)
    assert policy_file.name == licences.POLICY_FILE
    assert licences.main(["check", "sbom.cdx.json"]) == 0


def test_check_cannot_run_without_its_inputs(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exit status 2 for an unreadable policy or bill of materials."""
    bom = write_bom(tmp_path)
    missing = tmp_path / "missing"
    assert licences.main(["check", str(bom), "--policy", str(missing)]) == 2
    assert capsys.readouterr().err.startswith(
        f"licences: {missing}: cannot be read"
    )
    assert (
        licences.main(["check", str(missing), "--policy", str(policy_file)])
        == 2
    )
    assert capsys.readouterr().err.startswith(
        f"licences: {missing}: cannot be read"
    )


# --- the lockfile beside the bill of materials ---


def test_the_locked_packages_are_read_without_the_project(
    tmp_path: pathlib.Path,
) -> None:
    """Name and version of everything locked that comes from elsewhere."""
    lock = write_lock(
        tmp_path, ("zipp", "3.0"), ("attrs", "24.1"), ("Attrs", "23.0")
    )
    assert licences.read_lock(lock) == [
        ("Attrs", "23.0"),
        ("attrs", "24.1"),
        ("zipp", "3.0"),
    ]
    virtual = write_lock(tmp_path, ("attrs", "24.1"), project='virtual = "."')
    assert licences.read_lock(virtual) == [("attrs", "24.1")]


def test_a_package_from_another_directory_is_not_the_project(
    tmp_path: pathlib.Path,
) -> None:
    """Only the source ``.`` is the project itself."""
    lock = write_lock(tmp_path, project='editable = "vendor/thing"')
    assert licences.read_lock(lock) == [("weightstamp", "0.1.0.dev0")]


@pytest.mark.parametrize(
    ("content", "message"),
    [
        pytest.param("version = ", "cannot be read", id="not TOML"),
        pytest.param(
            'allowed = ["MIT"]\n',
            "holds no [[package]] table: is it a uv lockfile?",
            id="another file",
        ),
        pytest.param(
            "package = 1\n", "holds no [[package]] table", id="not a list"
        ),
        pytest.param(
            "package = [1]\n", "package 1 has no name", id="not a table"
        ),
        pytest.param(
            '[[package]]\nversion = "1.0"\n',
            "package 1 has no name",
            id="no name",
        ),
        pytest.param(
            '[[package]]\nname = "a"\nversion = "1"\n[[package]]\nname = "b"\n',
            "package 2 (b) has no version",
            id="no version",
        ),
        pytest.param(
            '[[package]]\nname = "b"\nversion = 2\nsource = "x"\n',
            "package 1 (b) has no version",
            id="version not text",
        ),
    ],
)
def test_a_malformed_lockfile_is_refused(
    tmp_path: pathlib.Path, content: str, message: str
) -> None:
    """A file that is not a uv lockfile is an error, not an empty list."""
    path = tmp_path / "uv.lock"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(licences.LockError) as raised:
        licences.read_lock(path)
    assert message in str(raised.value)


def test_a_missing_lockfile_is_refused(tmp_path: pathlib.Path) -> None:
    """Asked to compare with a lockfile, the gate needs one."""
    with pytest.raises(licences.LockError, match="cannot be read"):
        licences.read_lock(tmp_path / "uv.lock")


def absent(
    policy: licences.Policy,
    *locked: tuple[str, str],
    installed: tuple[tuple[str, str], ...] = (),
) -> list[licences.Verdict]:
    """Judges the locked packages against an environment of MIT packages."""
    components = [
        licences.Component(name, version, (("id", "MIT"),), "")
        for name, version in installed
    ]
    return licences.judge_locked(locked, components, policy)


def test_a_locked_package_in_the_bill_of_materials_needs_nothing_more(
    policy: licences.Policy,
) -> None:
    """It is judged already; names are compared as the package index does."""
    installed = (("attrs", "24.1"), ("typing_extensions", "4.15"))
    locked = (("Attrs", "24.1"), ("typing-extensions", "4.15"))
    assert absent(policy, *locked, installed=installed) == []


def test_a_locked_package_outside_the_bill_of_materials_fails(
    policy: licences.Policy,
) -> None:
    """A package installed only on another platform was never judged."""
    (verdict,) = absent(
        policy,
        ("attrs", "24.1"),
        ("wincolour", "0.4"),
        installed=(("attrs", "24.1"),),
    )
    assert verdict.component == licences.Component("wincolour", "0.4", (), "")
    assert verdict.licence is None
    assert verdict.problem == (
        "is locked but is not in the bill of materials, which describes one "
        "platform, so its licence has not been judged, and the policy "
        "records no manual determination for it: inspect it and record one "
        "(ADR 0004, rule 4)"
    )


def test_another_version_than_the_one_installed_was_not_judged(
    policy: licences.Policy,
) -> None:
    """The bill of materials speaks only for the version it holds."""
    (verdict,) = absent(
        policy, ("attrs", "25.0"), installed=(("attrs", "24.1"),)
    )
    assert verdict.component.version == "25.0"
    assert verdict.problem is not None


def test_a_determination_stands_in_for_the_bill_of_materials(
    policy: licences.Policy,
) -> None:
    """A recorded inspection of that very version judges the package."""
    (verdict,) = absent(policy, ("Grimp", "3.20"))
    assert verdict.problem is None
    assert verdict.licence == "BSD-2-Clause"
    assert verdict.determination == policy.determinations["grimp"]
    assert verdict.component == licences.Component(
        "Grimp", "3.20", (("name", BSD_NAME),), ""
    )


def test_a_determination_for_another_version_does_not_stand_in(
    policy: licences.Policy,
) -> None:
    """The locked version is the one that has to have been inspected."""
    (verdict,) = absent(policy, ("grimp", "4.0"))
    assert verdict.licence is None
    assert verdict.problem == (
        "is locked but is not in the bill of materials, which describes one "
        "platform, and the manual determination of 2026-12-13 is for grimp "
        "3.20: inspect this release and record the determination again "
        "(ADR 0004, rule 4)"
    )


def test_a_locked_package_is_held_to_the_same_rule(
    policy: licences.Policy,
) -> None:
    """A determination says what the licence is; the rule decides."""
    refused, excepted, misjudged = absent(
        policy,
        ("copyleft", "1.0"),
        ("sigstore_models", "0.0.8"),
        ("misjudged", "1.0"),
    )
    assert refused.problem is not None
    assert "licence GPL-3.0-only is outside the rule" in refused.problem
    assert excepted.problem is None
    assert excepted.exception == policy.exceptions["sigstore-models"]
    assert misjudged.problem == (
        f'MIT is not a licence that "{BSD_NAME}" can denote'
    )


def test_check_compares_the_lockfile_with_the_bill_of_materials(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """With ``--lock``, a locked package nobody judged fails the gate."""
    bom = write_bom(tmp_path, component("attrs", ident("MIT"), version="24.1"))
    lock = write_lock(tmp_path, ("attrs", "24.1"), ("wincolour", "0.4"))
    arguments = ["check", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--lock", str(lock)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        f"{lock}: wincolour 0.4: is locked but is not in the bill of "
        "materials, which describes one platform, so its licence has not "
        "been judged, and the policy records no manual determination for "
        "it: inspect it and record one (ADR 0004, rule 4)",
        f"licences: 1 of 2 component(s) and locked package(s) fail "
        f"{policy_file}",
    ]
    assert licences.main(arguments) == 0


def test_check_reports_the_locked_packages_it_judged_by_determination(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exit status 0, and the output says what the lockfile added."""
    bom = write_bom(tmp_path, component("attrs", ident("MIT"), version="24.1"))
    lock = write_lock(
        tmp_path,
        ("attrs", "24.1"),
        ("grimp", "3.20"),
        ("sigstore-models", "0.0.8"),
    )
    arguments = ["check", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--lock", str(lock)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "licences: named exceptions relied on: sigstore-models (MIT)",
        "licences: manual determinations relied on: grimp (BSD-2-Clause), "
        "sigstore-models (MIT)",
        "licences: named exceptions matching no component (no failure): cffi, "
        "hypothesis, mldsa, typing_extensions",
        "licences: manual determinations not needed (no failure): copyleft, "
        "custom, misjudged, oddball, twofold",
        "licences: locked packages outside the bill of materials, judged by "
        "their manual determinations: grimp 3.20, sigstore-models 0.0.8",
        f"licences: 1 component(s) and 2 locked package(s) outside the bill "
        f"of materials pass {policy_file}",
    ]


def test_check_says_so_when_the_lockfile_adds_nothing(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Every locked package in the bill of materials: none to add."""
    bom = write_bom(tmp_path, component("attrs", ident("MIT"), version="24.1"))
    lock = write_lock(tmp_path, ("attrs", "24.1"))
    arguments = ["check", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--lock", str(lock)]) == 0
    assert capsys.readouterr().out.splitlines()[-2:] == [
        "licences: locked packages outside the bill of materials, judged by "
        "their manual determinations: none",
        f"licences: 1 component(s) and 0 locked package(s) outside the bill "
        f"of materials pass {policy_file}",
    ]


def test_check_cannot_run_with_an_unreadable_lockfile(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Exit status 2, naming the file."""
    bom = write_bom(tmp_path, component("attrs", ident("MIT")))
    missing = tmp_path / "no-such.lock"
    arguments = ["check", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--lock", str(missing)]) == 2
    assert capsys.readouterr().err.startswith(
        f"licences: {missing}: cannot be read"
    )


def test_notices_do_not_take_a_lockfile(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The notices describe the bill of materials and nothing else."""
    with pytest.raises(SystemExit) as raised:
        licences.main(["notices", "x", "--lock", "uv.lock"])
    assert raised.value.code == 2
    assert "unrecognized arguments: --lock" in capsys.readouterr().err


def test_a_sub_command_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    """Running the module without ``check`` or ``notices`` is a usage error."""
    with pytest.raises(SystemExit) as raised:
        licences.main([])
    assert raised.value.code == 2
    assert "usage: python -m devtools.licences" in capsys.readouterr().err


# --- the notices ---


def notices_components() -> list[dict[str, Any]]:
    """A small environment that touches every kind of notice."""
    return [
        component("packaging", expression("Apache-2.0 OR BSD-2-Clause")),
        component("attrs", ident("MIT"), copyright="Copyright (c) 2015 Hynek"),
        component("hypothesis", ident("MPL-2.0"), version="6.170.29"),
        component("grimp", named(BSD_NAME), version="3.20"),
        component("sigstore-models", version="0.0.8"),
        component("Zope", ident("MIT"), ident("Apache-2.0"), version=""),
        component("choice", expression("GPL-3.0-only OR (MIT AND Apache-2.0)")),
    ]


EXPECTED_NOTICES = (
    pathlib.Path(__file__).parent / "data" / "expected-notices.md"
).read_text(encoding="utf-8")


def test_the_fixed_copyright_text_is_the_one_the_brief_gives() -> None:
    """Used where the bill of materials carries no copyright notice."""
    assert licences.NO_COPYRIGHT == (
        "Copyright notice not present in package metadata; see the licence "
        "file distributed with the package"
    )


def test_notices_are_written_in_full(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The file is exactly the expected one.

    A header saying that it is generated and how; then name, version,
    licence and copyright notice for every package, sorted, with named
    exceptions, determinations and the licence relied on marked.
    """
    bom = write_bom(tmp_path, *notices_components())
    monkeypatch.chdir(tmp_path)
    assert licences.main(["notices", str(bom)]) == 0
    written = tmp_path / licences.NOTICES_FILE
    assert written.read_text(encoding="utf-8") == EXPECTED_NOTICES
    assert b"\r" not in written.read_bytes()
    assert capsys.readouterr().out == "licences: wrote THIRD_PARTY_NOTICES.md\n"


def test_notices_do_not_depend_on_the_order_of_the_components(
    tmp_path: pathlib.Path, policy_file: pathlib.Path
) -> None:
    """The same environment always gives the same bytes."""
    outputs = set()
    components = notices_components()
    orders = [components[::-1]] + [
        components[shift:] + components[:shift]
        for shift in range(len(components))
    ]
    for number, order in enumerate(orders):
        bom = write_bom(tmp_path, *order)
        target = tmp_path / f"notices-{number}.md"
        arguments = ["notices", str(bom), "--policy", str(policy_file)]
        assert licences.main([*arguments, "--output", str(target)]) == 0
        outputs.add(target.read_bytes())
    assert outputs == {EXPECTED_NOTICES.encode()}


def test_notices_check_passes_on_an_up_to_date_file(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """``--check`` writes nothing and exits 0 when the file matches."""
    bom = write_bom(tmp_path, *notices_components())
    committed = tmp_path / "NOTICES.md"
    committed.write_text(EXPECTED_NOTICES, encoding="utf-8")
    arguments = ["notices", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--check", str(committed)]) == 0
    assert capsys.readouterr().out == f"licences: {committed} is up to date\n"
    assert not (tmp_path / licences.NOTICES_FILE).exists()


def test_notices_check_fails_on_a_stale_file(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """``--check`` exits 1, shows the difference and leaves the file alone."""
    bom = write_bom(tmp_path, *notices_components())
    committed = tmp_path / "NOTICES.md"
    stale = EXPECTED_NOTICES.replace("## attrs 1.0", "## attrs 0.9")
    committed.write_text(stale, encoding="utf-8")
    arguments = ["notices", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--check", str(committed)]) == 1
    output = capsys.readouterr().out.splitlines()
    assert output[0] == f"--- {committed}"
    assert output[1] == "+++ generated from the bill of materials"
    assert "-## attrs 0.9" in output
    assert "+## attrs 1.0" in output
    assert output[-1] == (
        f"{committed}: out of date; regenerate it with python -m "
        "devtools.licences notices"
    )
    assert committed.read_text(encoding="utf-8") == stale


def test_notices_check_fails_on_a_missing_file(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A file that was never committed is as stale as can be."""
    bom = write_bom(tmp_path, *notices_components())
    missing = tmp_path / "NOTICES.md"
    arguments = ["notices", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--check", str(missing)]) == 1
    assert capsys.readouterr().out.startswith(f"{missing}: cannot be read")


def test_notices_are_not_written_while_the_gate_fails(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """No attribution is generated for an environment that does not pass."""
    bom = write_bom(tmp_path, component("readline", ident("GPL-3.0-only")))
    target = tmp_path / "NOTICES.md"
    arguments = ["notices", str(bom), "--policy", str(policy_file)]
    assert licences.main([*arguments, "--output", str(target)]) == 1
    assert not target.exists()
    assert "readline 1.0: licence GPL-3.0-only" in capsys.readouterr().out


def test_notices_cannot_be_rendered_from_a_failing_verdict(
    policy: licences.Policy,
) -> None:
    """The generator itself refuses, whoever calls it."""
    failing = judge(policy, "readline", ident("GPL-3.0-only"))
    unknown = judge(policy, "mystery")
    with pytest.raises(ValueError, match="readline fails the policy"):
        licences.render_notices([failing], policy)
    with pytest.raises(ValueError, match="mystery fails the policy"):
        licences.render_notices([unknown], policy)


def test_notices_take_either_check_or_output(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Checking and writing at once is a usage error."""
    with pytest.raises(SystemExit) as raised:
        licences.main(["notices", "x", "--check", "a", "--output", "b"])
    assert raised.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_the_module_runs_as_a_script(
    tmp_path: pathlib.Path,
    policy_file: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``python -m devtools.licences`` exits with the status of ``main``."""
    bom = write_bom(tmp_path, component("readline", ident("GPL-3.0-only")))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["licences", "check", str(bom)])
    monkeypatch.delitem(sys.modules, "devtools.licences")
    with pytest.raises(SystemExit) as raised:
        runpy.run_module("devtools.licences", run_name="__main__")
    assert raised.value.code == 1


# --- the project's own policy ---


def test_the_projects_policy_holds_the_owners_rulings() -> None:
    """The rule and the twelve named exceptions are the ones ruled.

    Eight were ruled on 2026-12-09 and four on 2026-12-13. A change here is
    a change of policy and needs the owner.
    """
    policy = licences.load_policy(REPOSITORY / licences.POLICY_FILE)
    first = datetime.date(2026, 12, 9)
    second = datetime.date(2026, 12, 13)
    assert policy.allowed == {
        "mit",
        "bsd-2-clause",
        "bsd-3-clause",
        "apache-2.0",
    }
    assert {
        key: (item.name, licences.show(item.licence), item.scope, item.ruled)
        for key, item in policy.exceptions.items()
    } == {
        "cffi": ("cffi", "MIT-0", "runtime", first),
        "typing-extensions": ("typing_extensions", "PSF-2.0", "runtime", first),
        "certifi": ("certifi", "MPL-2.0", "runtime", first),
        "dnspython": ("dnspython", "ISC", "runtime", first),
        "email-validator": ("email-validator", "Unlicense", "runtime", first),
        "sigstore-models": ("sigstore-models", "MIT", "runtime", first),
        "hypothesis": ("hypothesis", "MPL-2.0", "development", first),
        "pathspec": ("pathspec", "MPL-2.0", "development", first),
        "fqdn": ("fqdn", "MPL-2.0", "development", second),
        "isoduration": ("isoduration", "ISC", "development", second),
        "chardet": ("chardet", "0BSD", "development", second),
        # Ruled as PSF-2.0; the bill of materials reports Python-2.0, and
        # the gate compares with what the bill of materials says.
        "defusedxml": ("defusedxml", "Python-2.0", "development", second),
    }


def test_the_projects_policy_maps_only_unambiguous_spellings() -> None:
    """Family names such as "BSD License" are never mapped to one licence."""
    policy = licences.load_policy(REPOSITORY / licences.POLICY_FILE)
    assert BSD_NAME.casefold() in policy.ambiguous
    assert APACHE_NAME.casefold() in policy.ambiguous
    assert MPL_NAME.casefold() in policy.ambiguous
    assert policy.spellings == {
        "license :: osi approved :: mit license": "MIT",
        "mit license": "MIT",
    }


def test_the_projects_determinations_settle_what_they_must() -> None:
    """Each determination names a licence its metadata can denote.

    One package has blank metadata; the others give only an ambiguous
    classifier. Each is judged here as the release, and with the metadata,
    that its determination records.
    """
    policy = licences.load_policy(REPOSITORY / licences.POLICY_FILE)
    assert {
        key: (item.declared, licences.show(item.licence))
        for key, item in policy.determinations.items()
    } == {
        "sigstore-models": ((), "MIT"),
        "pathspec": ((MPL_NAME,), "MPL-2.0"),
        "arrow": ((APACHE_NAME,), "Apache-2.0"),
        "pip-api": ((APACHE_NAME,), "Apache-2.0"),
        "pip-audit": ((APACHE_NAME,), "Apache-2.0"),
        "sortedcontainers": ((APACHE_NAME,), "Apache-2.0"),
        "grimp": ((BSD_NAME,), "BSD-2-Clause"),
        "import-linter": ((BSD_NAME,), "BSD-2-Clause"),
        "colorama": ((BSD_NAME,), "BSD-3-Clause"),
    }
    for key, item in policy.determinations.items():
        entries = [named(name) for name in item.declared]
        settled = judge(policy, key, *entries, version=item.version)
        assert settled.problem is None, key
        assert settled.determination == item
        moved_on = judge(policy, key, *entries, version=item.version + ".1")
        assert moved_on.problem is not None, key
    audit = policy.determinations["pip-audit"].version
    assert judge(policy, "pip_audit", named(BSD_NAME), version=audit).problem
    assert (
        judge(policy, "certifi", ident("MPL-2.0"), named(MPL_NAME)).problem
        is None
    )
    assert judge(policy, "fqdn", named(MPL_NAME)).problem is not None


def test_every_package_the_project_locks_can_be_judged() -> None:
    """The project's lockfile holds nothing the policy has not seen.

    A package that a bill of materials written on Linux leaves out, because
    it is installed on another platform only, has a determination for the
    locked version. The packages with a determination stand in here for an
    environment that holds everything else.
    """
    policy = licences.load_policy(REPOSITORY / licences.POLICY_FILE)
    locked = licences.read_lock(REPOSITORY / "uv.lock")
    names = {licences.package_key(name) for name, _ in locked}
    assert "weightstamp" not in names
    assert "colorama" in names
    determined = [
        (name, version)
        for name, version in locked
        if licences.package_key(name) in policy.determinations
    ]
    verdicts = licences.judge_locked(determined, [], policy)
    assert len(verdicts) == len(determined)
    assert [
        f"{verdict.component.name}: {verdict.problem}"
        for verdict in verdicts
        if verdict.problem is not None
    ] == []
