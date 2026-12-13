"""The vocabulary carries the mappings of the LinkML source.

``exact_mappings`` become ``skos:exactMatch``, ``close_mappings`` become
``skos:closeMatch``: on the class of a namespace, on its attributes and on
the permissible values of an enum (units, quantity kinds).
"""

from __future__ import annotations

import json
from pathlib import Path

from pyld import jsonld

from ifdd_model.schema import IfddSchema
from ifdd_model.vocab import build

SKOS = "http://www.w3.org/2004/02/skos/core#"

TYPE_SOURCE = """\
id: https://type/v1/mapped/
name: mapped
title: Mapped
description: Test namespace with mappings.
version: 0.1.0
in_language: en
prefixes:
  linkml: https://w3id.org/linkml/
  mapped: https://type/v1/mapped/
  ext: https://example.org/ext/
default_prefix: mapped
default_range: string
imports:
- linkml:types
classes:
  Mapped:
    class_uri: mapped:schema
    title: Mapped
    exact_mappings:
    - ext:Thing
    close_mappings:
    - ext:SimilarThing
    attributes:
      one:
        slot_uri: mapped:one
        title: One
        rank: 10
        exact_mappings:
        - ext:one
      two:
        slot_uri: mapped:two
        title: Two
        rank: 20
        exact_mappings:
        - ext:two
        - ext:zwei
        close_mappings:
        - ext:nearlyTwo
      none:
        slot_uri: mapped:none
        title: None
        rank: 30
"""

ENUM_SOURCE = """\
id: https://unit/v1/kind/
name: kind
title: Kinds
in_language: en
prefixes:
  linkml: https://w3id.org/linkml/
  kind: https://unit/v1/kind/
  qudt: http://qudt.org/schema/qudt/
  ext: https://example.org/ext/
default_prefix: kind
imports:
- linkml:types
enums:
  Kind:
    enum_uri: qudt:QuantityKind
    permissible_values:
      Near:
        meaning: kind:Near
        title: Near
        close_mappings:
        - ext:Near
"""


def vocabulary(tmp_path: Path, text: str) -> dict:
    source = tmp_path / "source.yaml"
    source.write_text(text)
    return build(IfddSchema.load(source))


def by_id(doc: dict) -> dict[str, dict]:
    return {n["@id"]: n for n in doc["@graph"]}


def test_attribute_mappings(tmp_path):
    nodes = by_id(vocabulary(tmp_path, TYPE_SOURCE))
    assert nodes["https://type/v1/mapped/one"]["exactMatch"] == "https://example.org/ext/one"
    two = nodes["https://type/v1/mapped/two"]
    assert two["exactMatch"] == ["https://example.org/ext/two", "https://example.org/ext/zwei"]
    assert two["closeMatch"] == "https://example.org/ext/nearlyTwo"
    assert "exactMatch" not in nodes["https://type/v1/mapped/none"]
    assert "closeMatch" not in nodes["https://type/v1/mapped/none"]


def test_class_mappings(tmp_path):
    cls = by_id(vocabulary(tmp_path, TYPE_SOURCE))["https://type/v1/mapped/schema"]
    assert cls["exactMatch"] == "https://example.org/ext/Thing"
    assert cls["closeMatch"] == "https://example.org/ext/SimilarThing"


def test_enum_close_mapping(tmp_path):
    near = by_id(vocabulary(tmp_path, ENUM_SOURCE))["https://unit/v1/kind/Near"]
    assert near["closeMatch"] == "https://example.org/ext/Near"
    assert "exactMatch" not in near


def test_mappings_are_skos_links(tmp_path):
    """In RDF the mappings are IRIs under skos:exactMatch and skos:closeMatch."""
    doc = vocabulary(tmp_path, TYPE_SOURCE)
    nquads = jsonld.to_rdf(json.loads(json.dumps(doc)), {"format": "application/n-quads"})
    assert f"<https://type/v1/mapped/two> <{SKOS}exactMatch> <https://example.org/ext/zwei> ." in nquads
    assert f"<https://type/v1/mapped/two> <{SKOS}closeMatch> <https://example.org/ext/nearlyTwo> ." in nquads
    assert f"<https://type/v1/mapped/schema> <{SKOS}closeMatch> <https://example.org/ext/SimilarThing> ." in nquads
