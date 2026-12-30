"""The examples put origin and history of a value into one group.

Code under test: ``slot_group`` in ``src/linkml/type/base.yaml``; ``slot_group`` in
``src/linkml/type/product.yaml``.

Before
    ``origin`` and the terms of the backend (``c_created``, ``c_modified``, …) stood
    between the terms of the subject, in every aspect and in the domain examples.

After
    They belong to the group "Origin and history", which has the same name in every
    namespace and comes after the subject.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

INSTANCE = next(Path(__file__).resolve().parent.parent.glob("{{*"))
#: The published vocabularies; ``just compare`` makes sure that the sources give exactly these.
#: A test of the template, because the sources of an instance are its own.
VOCABULARIES = sorted((INSTANCE / "tests" / "reference" / "type").glob("*/index.jsonld"))


@pytest.fixture(params=VOCABULARIES, ids=lambda path: path.parent.name)
def terms(request) -> dict[str, dict]:
    """The vocabulary of one example: name -> node."""
    nodes = json.loads(request.param.read_text())["@graph"]
    result = {n["@id"].rstrip("/").rsplit("/", 1)[-1]: n for n in nodes}
    if not history_of(result):
        pytest.skip("has no terms about origin and history")
    return result


def history_of(terms: dict[str, dict]) -> set[str]:
    return {name for name in terms if name == "origin" or name.startswith("c_")}


def test_exactly_the_terms_about_origin_and_history_are_grouped(terms):
    grouped = {name for name, node in terms.items() if "group" in node}
    assert grouped == history_of(terms)


def test_the_group_is_called_the_same_everywhere(terms):
    group = terms.get("provenance", {})
    assert group.get("@type") == "sh:PropertyGroup"
    assert group["label"] == {"en": "Origin and history", "de": "Herkunft und Verlauf"}
