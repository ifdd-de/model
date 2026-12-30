(ifdd-model-linkml)=
# From LinkML to JSON-LD

## One source per namespace

Every namespace has exactly one LinkML file. It stands alone: terms that
every context needs (`objType`, `objName`, `origin`, `publisher`, the `c_*`
terms …) are written out in each file, because each context defines them in
its own namespace. The backend finds the namespace of a context by expanding
its `c_*` terms. A shared imported module would put these terms into one
namespace for all contexts.

| LinkML | schema service | type or unit service |
|---|---|---|
| schema `id` | prefix of the own namespace | `owl:Ontology` node |
| schema `name` | file name `<name>.jsonld` (context name) | directory `<name>/` |
| class with `class_uri: <prefix>:schema` | header node `rdfs:Class` | `rdfs:Class` node |
| attributes of that class | terms with `@type`/`@container` | `rdf:Property` nodes |
| other classes (only `class_uri`) | target of `@type: @id` | `rdfs:range` |
| enum with `enum_uri` (units) | – | one node per permissible value |

A schema without a class in its own namespace (for example a vocabulary for
time series) gets a vocabulary but no context.

The sources always use the base URLs `https://schema/v1`, `https://type/v1`
and `https://unit/v1`. The build replaces them with the URLs of the
installation (`.env`) after comparing with the references.

## JSON-LD context

The context comes from `gen-jsonld-context` with the options
`--no-metadata --fix-multivalue-containers --xsd-anyuri-as-iri`. A short
post-processing step (`ifdd_model.context`) then:

- removes `@vocab`, so that undefined terms stay undefined and `ifdd-ct check`
  can report them, and writes every term as `prefix:term`;
- removes the terms LinkML writes for classes;
- removes `@type: @id` from embedded values (`inlined: true`, e.g.
  `QuantityValue`);
- removes the `linkml:` prefix;
- adds `@version: 1.1`, the alias `type`, the term `schemaVersion` and the
  header node with the class description and the schema version.

Ranges: `datetime`, `date` and the own types `gyear`, `duration` give
`@type` with the XSD datatype; a class range or `uriorcurie` gives
`@type: @id`; `multivalued: true` gives `@container: @set`.

## Vocabulary

The vocabulary is written by `ifdd_model.vocab`:

| Vocabulary | LinkML |
|---|---|
| `rdfs:label` (en, de) | `title`, annotation `title_de` |
| `rdfs:comment` (en, de) | `description`, annotation `description_de` |
| `sh:order` | `rank` |
| `sh:group`, `sh:PropertyGroup` | `slot_group` of an attribute; the slot it names has `is_grouping_slot: true`, `title`, `rank` |
| `rdfs:range` | `range` (not for text and `uriorcurie`) |
| `qudt:hasQuantityKind` | annotation `quantity_kind` |
| `qudt:applicableUnit` | annotation `applicable_units` (IRIs, separated by spaces) |
| `sh:minInclusive`, `sh:maxInclusive` | `minimum_value`, `maximum_value` |
| `qudt:hasUnit` (term `boundsUnit`) | unit of the bounds: annotation `bounds_unit`, else the only applicable unit |
| `qudt:symbol` (units) | `unit.symbol` |
| `qudt:hasQuantityKind` (units) | `unit.has_quantity_kind` |
| `skos:exactMatch` | `exact_mappings` (class, attributes, units, quantity kinds) |
| `skos:closeMatch` | `close_mappings` (class, attributes, units, quantity kinds) |
| `qudt:conversionMultiplier` (units) | annotation `conversion_multiplier` (decimal number as text) |
| `qudt:conversionOffset` (units) | annotation `conversion_offset` (decimal number as text) |

For quantity kinds, `qudt:applicableUnit` is derived from the units that
point to them.

Every unit needs both conversion annotations; `tests/test_units.py` checks
that. A value in the SI unit is the value times the multiplier plus the
offset (degree Celsius: multiplier 1, offset 273.15 to kelvin). The numbers
are written as text with the datatype `xsd:decimal`, so `0.01` stays exact.

Bounds hold in one unit, written as `qudt:hasUnit` of the property. With
one applicable unit the bounds hold in it. With several, the annotation
`bounds_unit` names one of them (an IRI out of `applicable_units`); the
generator refuses bounds with several units but without `bounds_unit`, and
`bounds_unit` without bounds. A time series API converts a value into this
unit before it compares it with the bounds.

Use `exact_mappings` only for a term that means exactly the same, and
`close_mappings` for one that is very similar but not the same.

## Groups

`slot_group` puts related terms together. It names a slot of the same source
with `is_grouping_slot: true`:

```yaml
slots:
  provenance:
    is_grouping_slot: true
    title: Origin and history
    rank: 900
classes:
  Product:
    attributes:
      origin:
        slot_group: provenance
```

A group does not change the meaning of the data and is no term of the
JSON-LD context. ifdd-ui shows its terms in a section that is closed at first.
