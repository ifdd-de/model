"""Units must be convertible and agree with their quantity kinds.

These rules hold for every model, not only for the examples: each unit
carries a symbol, a quantity kind, a QUDT match and its conversion to the SI
unit (``qudt:conversionMultiplier``, ``qudt:conversionOffset``, written as
``xsd:decimal``), so that values in different units can be compared.
"""

from __future__ import annotations

import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from pyld import jsonld

ROOT = Path(__file__).resolve().parent.parent
QUDT = "http://qudt.org/schema/qudt/"
SKOS = "http://www.w3.org/2004/02/skos/core#"
DECIMAL = "http://www.w3.org/2001/XMLSchema#decimal"


def unit_service_nodes(built: Path) -> dict[str, dict]:
    """All expanded nodes of the unit service, by IRI."""
    nodes = {}
    for path in sorted((built / "base" / "unit").glob("*/index.jsonld")):
        for node in jsonld.expand(json.loads(path.read_text())):
            nodes[node["@id"]] = node
    return nodes


def of_type(nodes: dict[str, dict], type_iri: str) -> dict[str, dict]:
    return {iri: n for iri, n in nodes.items() if type_iri in n.get("@type", [])}


def one(node: dict, prop: str) -> dict:
    values = node.get(prop, [])
    assert len(values) == 1, f"{node['@id']}: expected one {prop}, got {values}"
    return values[0]


def test_there_are_units(built):
    assert of_type(unit_service_nodes(built), QUDT + "Unit")


def test_every_unit_is_convertible(built):
    for iri, unit in of_type(unit_service_nodes(built), QUDT + "Unit").items():
        assert one(unit, QUDT + "symbol")["@value"], iri
        assert one(unit, QUDT + "hasQuantityKind")["@id"], iri
        assert unit.get(SKOS + "exactMatch") or unit.get(SKOS + "closeMatch"), f"{iri}: no QUDT match"
        multiplier = one(unit, QUDT + "conversionMultiplier")
        offset = one(unit, QUDT + "conversionOffset")
        for literal in (multiplier, offset):
            assert literal["@type"] == DECIMAL, f"{iri}: {literal} is not xsd:decimal"
            Decimal(literal["@value"])
        assert Decimal(multiplier["@value"]) > 0, iri


def test_units_and_quantity_kinds_agree(built):
    nodes = unit_service_nodes(built)
    units = of_type(nodes, QUDT + "Unit")
    kinds = of_type(nodes, QUDT + "QuantityKind")
    for iri, unit in units.items():
        kind = one(unit, QUDT + "hasQuantityKind")["@id"]
        assert kind in kinds, f"{iri}: quantity kind {kind} is not described"
        assert {"@id": iri} in kinds[kind].get(QUDT + "applicableUnit", []), f"{kind} does not list {iri}"
    for kind, node in kinds.items():
        for ref in node.get(QUDT + "applicableUnit", []):
            assert ref["@id"] in units, f"{kind}: applicable unit {ref['@id']} is not described"
            assert one(units[ref["@id"]], QUDT + "hasQuantityKind")["@id"] == kind


UNIT_SOURCE = """\
id: https://unit/v1/unit/
name: unit
title: Units
description: Test units.
in_language: en
prefixes:
  linkml: https://w3id.org/linkml/
  unit: https://unit/v1/unit/
  quantitykind: https://unit/v1/quantitykind/
  qudt: http://qudt.org/schema/qudt/
  qudtunit: http://qudt.org/vocab/unit/
default_prefix: unit
imports:
- linkml:types
enums:
  Unit:
    enum_uri: qudt:Unit
    permissible_values:
      MilliX:
        meaning: unit:MilliX
        title: Milli test unit
        annotations:
          conversion_multiplier: '{multiplier}'
          conversion_offset: '0'
        unit:
          symbol: mX
          has_quantity_kind: quantitykind:X
        exact_mappings:
        - qudtunit:MilliX
"""


def run_vocab(tmp_path: Path, multiplier: str) -> subprocess.CompletedProcess:
    source = tmp_path / "unit.yaml"
    source.write_text(UNIT_SOURCE.format(multiplier=multiplier))
    return subprocess.run([sys.executable, "-m", "ifdd_model.vocab", str(source), str(tmp_path / "out.jsonld")],
                          cwd=ROOT, capture_output=True, text=True)


def test_conversion_keeps_the_decimal_text(tmp_path):
    result = run_vocab(tmp_path, "0.001")
    assert result.returncode == 0, result.stderr
    doc = json.loads((tmp_path / "out.jsonld").read_text())
    (unit,) = [n for n in doc["@graph"] if n["@id"].endswith("/MilliX")]
    assert unit["conversionMultiplier"] == "0.001"
    nquads = jsonld.to_rdf(doc, {"format": "application/n-quads"})
    assert f'<{QUDT}conversionMultiplier> "0.001"^^<{DECIMAL}>' in nquads


@pytest.mark.parametrize("multiplier", ["1e", "one", ""])
def test_conversion_must_be_a_decimal(tmp_path, multiplier):
    result = run_vocab(tmp_path, multiplier)
    assert result.returncode != 0
    assert "not a decimal number" in result.stderr
