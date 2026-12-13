"""Write tests/qudt/extract.ttl: the QUDT facts the example units are checked against.

The extract keeps the test independent of the network. Run it again when the
example units change or QUDT is updated:

    git clone --depth 1 --branch <tag> https://github.com/qudt/qudt-public-repo.git qudt
    python tests/qudt/make_extract.py qudt <tag>

It reads the example sources (src/linkml/unit/*.yaml of the template), takes
the QUDT IRIs of their exact mappings and copies, for units, rdf:type,
qudt:symbol, qudt:conversionMultiplier and qudt:conversionOffset, and for
quantity kinds rdf:type.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml
from rdflib import RDF, Graph, Namespace, URIRef

TEMPLATE = Path(__file__).resolve().parents[2]
SOURCES = TEMPLATE / "{{cookiecutter.ifdd_model_prj_slug}}" / "src" / "linkml" / "unit"
OUT = Path(__file__).resolve().parent / "extract.ttl"
QUDT = Namespace("http://qudt.org/schema/qudt/")
FILES = ("src/main/rdf/vocab/unit/VOCAB_QUDT-UNITS-ALL.ttl",
         "src/main/rdf/vocab/quantitykinds/VOCAB_QUDT-QUANTITY-KINDS-ALL.ttl")


def mapped_iris() -> list[str]:
    iris = []
    for path in sorted(SOURCES.glob("*.yaml")):
        doc = yaml.safe_load(path.read_text())
        prefixes = doc["prefixes"]
        for enum in doc["enums"].values():
            for pv in enum["permissible_values"].values():
                for curie in pv.get("exact_mappings", []):
                    prefix, local = curie.split(":", 1)
                    iris.append(prefixes[prefix] + local)
    return iris


def main(qudt_dir: str, tag: str) -> int:
    full = Graph()
    for f in FILES:
        full.parse(Path(qudt_dir) / f)
    commit = subprocess.run(["git", "-C", qudt_dir, "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    out = Graph()
    out.bind("qudt", QUDT)
    out.bind("unit", "http://qudt.org/vocab/unit/")
    out.bind("quantitykind", "http://qudt.org/vocab/quantitykind/")
    for iri in mapped_iris():
        s = URIRef(iri)
        types = list(full.objects(s, RDF.type))
        if not types:
            print(f"not in QUDT {tag}: {iri}", file=sys.stderr)
            return 1
        for t in types:
            if t in (QUDT.Unit, QUDT.QuantityKind):
                out.add((s, RDF.type, t))
        for p in (QUDT.symbol, QUDT.conversionMultiplier, QUDT.conversionOffset):
            for o in full.objects(s, p):
                out.add((s, p, o))
    header = (
        f"# Extract of QUDT {tag} (https://github.com/qudt/qudt-public-repo, commit {commit}),\n"
        "# files VOCAB_QUDT-UNITS-ALL.ttl and VOCAB_QUDT-QUANTITY-KINDS-ALL.ttl.\n"
        "# QUDT is licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).\n"
        "# Written by tests/qudt/make_extract.py; do not edit by hand.\n\n")
    OUT.write_text(header + out.serialize(format="turtle").rstrip("\n") + "\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
