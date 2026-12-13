"""Bounds of a property hold in one unit, written as ``qudt:hasUnit``.

With one applicable unit the bounds hold in it; with several the annotation
``bounds_unit`` names one of them. A source that leaves this open is refused,
so a time series API can convert a value before it compares it with the
bounds.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pyld import jsonld

from ifdd_model.schema import IfddSchema
from ifdd_model.vocab import build

QUDT = "http://qudt.org/schema/qudt/"
W, KW = "https://unit/v1/unit/W", "https://unit/v1/unit/KiloW"

HEAD = """\
id: https://type/v1/bounded/
name: bounded
title: Bounded
description: Test namespace with bounds.
version: 0.1.0
in_language: en
prefixes:
  linkml: https://w3id.org/linkml/
  bounded: https://type/v1/bounded/
default_prefix: bounded
default_range: string
imports:
- linkml:types
slots:
"""


def slot(name: str, rank: int, extra: str = "", annotations: str = "") -> str:
    text = f"  {name}:\n    slot_uri: bounded:{name}\n    title: {name}\n    rank: {rank}\n    range: float\n"
    text += "".join(f"    {line}\n" for line in extra.splitlines())
    if annotations:
        text += "    annotations:\n" + "".join(f"      {line}\n" for line in annotations.splitlines())
    return text


BOUNDS = "minimum_value: 0\nmaximum_value: 10000"
TWO_UNITS = f"applicable_units: {W} {KW}"


def vocabulary(tmp_path: Path, slots: str) -> dict[str, dict]:
    source = tmp_path / "source.yaml"
    source.write_text(HEAD + slots)
    doc = build(IfddSchema.load(source))
    return {n["@id"]: n for n in doc["@graph"]}


def node(tmp_path: Path, extra: str, annotations: str) -> dict:
    return vocabulary(tmp_path, slot("power", 10, extra, annotations))["https://type/v1/bounded/power"]


def test_one_unit_is_the_unit_of_the_bounds(tmp_path):
    assert node(tmp_path, BOUNDS, f"applicable_units: {W}")["boundsUnit"] == W


def test_bounds_unit_names_one_of_several(tmp_path):
    power = node(tmp_path, BOUNDS, f"{TWO_UNITS}\nbounds_unit: {KW}")
    assert power["boundsUnit"] == KW
    assert power["applicableUnit"] == [W, KW]
    assert (power["sh:minInclusive"], power["sh:maxInclusive"]) == (0, 10000)


def test_several_units_without_bounds_unit_are_refused(tmp_path):
    with pytest.raises(ValueError, match="need the annotation bounds_unit"):
        node(tmp_path, BOUNDS, TWO_UNITS)


def test_bounds_unit_outside_the_applicable_units_is_refused(tmp_path):
    with pytest.raises(ValueError, match="is not one of applicable_units"):
        node(tmp_path, BOUNDS, f"{TWO_UNITS}\nbounds_unit: https://unit/v1/unit/V")


def test_bounds_unit_without_bounds_is_refused(tmp_path):
    with pytest.raises(ValueError, match="without minimum_value or maximum_value"):
        node(tmp_path, "", f"{TWO_UNITS}\nbounds_unit: {W}")


@pytest.mark.parametrize("extra", ["minimum_value: 0", "maximum_value: 10"])
def test_one_bound_is_enough(tmp_path, extra):
    assert node(tmp_path, extra, f"applicable_units: {W}")["boundsUnit"] == W


def test_no_unit_without_bounds_or_without_units(tmp_path):
    nodes = vocabulary(tmp_path, slot("count", 10, BOUNDS) + slot("power", 20, "", TWO_UNITS))
    assert "boundsUnit" not in nodes["https://type/v1/bounded/count"]
    assert "boundsUnit" not in nodes["https://type/v1/bounded/power"]


def test_bounds_unit_is_qudt_has_unit(tmp_path):
    """In RDF the unit of the bounds is an IRI under qudt:hasUnit."""
    source = tmp_path / "source.yaml"
    source.write_text(HEAD + slot("power", 10, BOUNDS, f"{TWO_UNITS}\nbounds_unit: {KW}"))
    doc = build(IfddSchema.load(source))
    nquads = jsonld.to_rdf(json.loads(json.dumps(doc)), {"format": "application/n-quads"})
    assert f"<https://type/v1/bounded/power> <{QUDT}hasUnit> <{KW}> ." in nquads
