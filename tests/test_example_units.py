"""Counter-checks bound to the example sources: units, quantity kinds and new terms.

The example units must agree with QUDT (tests/qudt/extract.ttl, written by
tests/qudt/make_extract.py from a pinned QUDT release): the IRI of each
exact match exists, and symbol, conversion multiplier and conversion offset
(absent = 0) are the same. The new terms of the generic namespaces are
checked in the reference files, which are the template examples of schema,
type and unit with the base URLs.
"""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Namespace, URIRef

TEMPLATE = Path(__file__).resolve().parent.parent
INSTANCE = TEMPLATE / "{{cookiecutter.ifdd_model_prj_slug}}"
REFERENCE = INSTANCE / "tests" / "reference"
QUDT = Namespace("http://qudt.org/schema/qudt/")
EXTRACT = Path(__file__).resolve().parent / "qudt" / "extract.ttl"

if str(INSTANCE) not in sys.path:
    sys.path.insert(0, str(INSTANCE))

from ifdd_model.schema import IfddSchema  # noqa: E402
from ifdd_model.vocab import build  # noqa: E402

UNITS = {"V", "KiloV", "A", "KiloA", "DEG_C", "PERCENT_RH", "W", "KiloW", "W-HR", "KiloW-HR",
         "V-A", "KiloV-A", "HZ", "PERCENT", "M", "M2", "M3"}
KINDS = {"Voltage", "ElectricCurrent", "Temperature", "RelativeHumidity", "ActivePower", "ApparentPower",
         "Energy", "Frequency", "DimensionlessRatio", "Length", "Area", "Volume"}


@pytest.fixture(scope="module")
def qudt() -> Graph:
    return Graph().parse(EXTRACT)


def vocabulary(name: str) -> dict[str, dict]:
    sources = sorted((INSTANCE / "src" / "linkml" / "unit").glob("*.yaml"))
    units = [IfddSchema.load(p) for p in sources]
    doc = build(IfddSchema.load(INSTANCE / "src" / "linkml" / "unit" / f"{name}.yaml"), units)
    return {n["@id"].rsplit("/", 1)[1]: n for n in doc["@graph"][1:]}


def disagreements(unit: dict, qudt: Graph) -> list[str]:
    """What differs between a unit node of the vocabulary and QUDT."""
    match = URIRef(unit["exactMatch"])
    if (match, RDF.type, QUDT.Unit) not in qudt:
        return [f"{match} is no QUDT unit"]
    out = []
    if str(qudt.value(match, QUDT.symbol)) != unit["symbol"]:
        out.append(f"symbol {unit['symbol']} != {qudt.value(match, QUDT.symbol)}")
    for key, prop in (("conversionMultiplier", QUDT.conversionMultiplier),
                      ("conversionOffset", QUDT.conversionOffset)):
        expected = Decimal(str(qudt.value(match, prop) or 0))
        if Decimal(unit[key]) != expected:
            out.append(f"{key} {unit[key]} != {expected}")
    return out


def test_the_example_units_and_kinds_of_this_release():
    assert set(vocabulary("unit")) == UNITS
    assert set(vocabulary("quantitykind")) == KINDS


def test_units_agree_with_qudt(qudt):
    problems = {name: d for name, unit in vocabulary("unit").items() if (d := disagreements(unit, qudt))}
    assert problems == {}


def test_quantity_kinds_exist_in_qudt(qudt):
    for name, kind in vocabulary("quantitykind").items():
        assert (URIRef(kind["exactMatch"]), RDF.type, QUDT.QuantityKind) in qudt, name


@pytest.mark.parametrize("key,wrong", [("conversionMultiplier", "100.0"), ("conversionOffset", "273"),
                                       ("symbol", "kWh"), ("exactMatch", "http://qudt.org/vocab/unit/KiloW-H")])
def test_a_wrong_value_is_found(qudt, key, wrong):
    """Counter-check: the comparison finds a changed value."""
    unit = dict(vocabulary("unit")["KiloW-HR"], **{key: wrong})
    assert disagreements(unit, qudt)


def test_celsius_has_an_offset():
    assert Decimal(vocabulary("unit")["DEG_C"]["conversionOffset"]) == Decimal("273.15")


def context(name: str) -> dict:
    return json.loads((REFERENCE / "schema" / f"{name}.jsonld").read_text())["@context"]


def vocab_node(namespace: str, term: str) -> dict:
    doc = json.loads((REFERENCE / "type" / namespace / "index.jsonld").read_text())
    (node,) = [n for n in doc["@graph"] if n["@id"] == f"https://type/v1/{namespace}/{term}"]
    return node


def test_product_has_a_model_name():
    assert context("product")["model_name"] == "product:model_name"
    node = vocab_node("product", "model_name")
    assert node["label"] == {"en": "Model", "de": "Modell"}
    assert vocab_node("product", "manufacturer")["order"] < node["order"] < vocab_node("product", "objType")["order"]


@pytest.mark.parametrize("term", ["inZone", "zoneHas"])
def test_location_has_zone_links(term):
    assert context("location")[term] == {"@id": f"location:{term}", "@type": "@id", "@container": "@set"}
    node = vocab_node("location", term)
    assert node["range"] == "https://type/v1/location/schema"
    assert set(node["label"]) == {"en", "de"} and set(node["comment"]) == {"en", "de"}


def test_zones_are_not_the_tree():
    """isPartOf stays single-valued; zones are the multi-valued, overlapping links."""
    assert "@container" not in context("location")["isPartOf"]
    assert "isPartOf" in vocab_node("location", "inZone")["comment"]["en"]


def test_function_texts_tell_required_from_rated():
    doc = json.loads((REFERENCE / "type" / "function" / "index.jsonld").read_text())
    ontology = doc["@graph"][0]
    assert "required values" in ontology["comment"]["en"]
    assert "geforderten Werten" in ontology["comment"]["de"]
    product = json.loads((REFERENCE / "type" / "product" / "index.jsonld").read_text())["@graph"][0]
    assert "rating values" in product["comment"]["en"]
    assert "Bemessungswerten" in product["comment"]["de"]
    assert vocab_node("function", "consumer")["comment"]["en"].startswith("What takes the result")
    assert vocab_node("function", "usedBy")["comment"]["en"] == "Products or functions that need this function."


@pytest.mark.parametrize(("term", "unit"), [("temperature", "DEG_C"), ("relativeHumidity", "PERCENT_RH")])
def test_climate_bounds_name_their_unit(term, unit):
    """With one applicable unit the bounds hold in it (qudt:hasUnit, term boundsUnit)."""
    node = vocab_node("climate.ops.example.ifdd.de", term)
    assert node["boundsUnit"] == f"https://unit/v1/unit/{unit}"
    assert node["applicableUnit"] == [node["boundsUnit"]]
