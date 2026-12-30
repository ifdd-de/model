"""Groups of terms: ``slot_group`` in LinkML becomes ``sh:group`` in the vocabulary.

Code under test: ``group_nodes()``, ``property_nodes()`` and ``build()`` in
``ifdd_model/vocab.py``; ``groups()`` and ``group_iri()`` in ``ifdd_model/schema.py``.

Before
    A source could name groups (``slot_group``, ``is_grouping_slot``), LinkML knows
    both. The vocabulary did not mention them, so a client had no way to show
    related terms together.

After
    Each group in use is a ``sh:PropertyGroup`` with label and order, and its terms
    point to it with ``sh:group``. A source without groups gives the same vocabulary
    as before.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pyld import jsonld

from ifdd_model.schema import IfddSchema
from ifdd_model.vocab import build

NS = "https://type/v1/grouped/"
SH = "http://www.w3.org/ns/shacl#"

# "changed" belongs to the group "history", "name" to none.
SOURCE = """\
id: https://type/v1/grouped/
name: grouped
title: Grouped
version: 0.1.0
in_language: en
prefixes:
  linkml: https://w3id.org/linkml/
  grouped: https://type/v1/grouped/
default_prefix: grouped
default_range: string
imports:
- linkml:types
slots:
  history:
    is_grouping_slot: true
    title: History
    rank: 900
    annotations:
      title_de: Verlauf
  unused:
    is_grouping_slot: true
    title: Unused
  ordinary:
    title: Ordinary
    rank: 1
classes:
  Grouped:
    class_uri: grouped:schema
    attributes:
      name:
        slot_uri: grouped:name
        rank: 10
      changed:
        slot_uri: grouped:changed
        rank: 20
        slot_group: history
"""


@pytest.fixture
def vocabulary(tmp_path: Path):
    """Builds the vocabulary of a source and returns its nodes in order."""
    def nodes(text: str = SOURCE) -> list[dict]:
        source = tmp_path / "source.yaml"
        source.write_text(text)
        return build(IfddSchema.load(source))["@graph"]

    return nodes


def node(nodes: list[dict], name: str) -> dict:
    return next(n for n in nodes if n["@id"] == NS + name)


# --- new --------------------------------------------------------------------------------


def test_a_term_points_to_its_group(vocabulary):
    assert node(vocabulary(), "changed").get("group") == NS + "history"


def test_a_group_has_labels_and_an_order(vocabulary):
    groups = [n for n in vocabulary() if n["@type"] == "sh:PropertyGroup"]
    assert groups == [{
        "@id": NS + "history",
        "@type": "sh:PropertyGroup",
        "label": {"en": "History", "de": "Verlauf"},
        "definedBy": NS,
        "order": 900,
    }]


def test_any_shacl_client_can_read_it(tmp_path):
    source = tmp_path / "source.yaml"
    source.write_text(SOURCE)
    expanded = jsonld.expand(build(IfddSchema.load(source)))

    assert node(expanded, "changed").get(SH + "group") == [{"@id": NS + "history"}]
    assert node(expanded, "history")["@type"] == [SH + "PropertyGroup"]


@pytest.mark.parametrize("name", ["missing", "ordinary"])
def test_a_group_that_is_none_is_refused(vocabulary, name):
    """A typing error, or a slot without ``is_grouping_slot: true``."""
    with pytest.raises(ValueError, match="is_grouping_slot"):
        vocabulary(SOURCE.replace("slot_group: history", f"slot_group: {name}"))


def test_a_group_without_a_rank_is_refused(vocabulary):
    """As for terms: without a rank the order would be left to chance."""
    with pytest.raises(ValueError, match="without rank"):
        vocabulary(SOURCE.replace("slot_group: history", "slot_group: unused"))


def test_a_vocabulary_without_a_class_may_have_groups_too(vocabulary):
    """There every slot is a term, except the groups."""
    head, _ = SOURCE.split("classes:")
    nodes = vocabulary(head.replace(
        "    title: Ordinary\n",
        "    title: Ordinary\n    slot_uri: grouped:ordinary\n    slot_group: history\n"))

    assert [n["@id"] for n in nodes if n["@type"] == "rdf:Property"] == [NS + "ordinary"]
    assert node(nodes, "ordinary")["group"] == NS + "history"


# --- unchanged --------------------------------------------------------------------------


def test_a_term_without_a_group_names_none(vocabulary):
    assert "group" not in node(vocabulary(), "name")


def test_a_group_is_not_a_term(vocabulary):
    assert [n["@id"] for n in vocabulary() if n["@type"] == "rdf:Property"] == [NS + "name", NS + "changed"]
