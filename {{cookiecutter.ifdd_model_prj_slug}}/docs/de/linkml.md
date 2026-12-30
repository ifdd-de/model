(ifdd-model-linkml)=
# Von LinkML zu JSON-LD

## Eine Quelle je Namensraum

Jeder Namensraum hat genau eine LinkML-Datei. Sie steht für sich: Terme, die
jeder Context braucht (`objType`, `objName`, `origin`, `publisher`, die
`c_*`-Terme …), stehen in jeder Datei ausgeschrieben, weil jeder Context sie
im eigenen Namensraum definiert. Das Backend erkennt den Namensraum eines
Contexts daran, wohin seine `c_*`-Terme expandieren. Ein gemeinsames,
importiertes Modul würde diese Terme für alle Contexts in einen Namensraum
legen.

| LinkML | schema-Dienst | type- oder unit-Dienst |
|---|---|---|
| Schema-`id` | Präfix des eigenen Namensraums | Knoten `owl:Ontology` |
| Schema-`name` | Dateiname `<name>.jsonld` (Context-Name) | Verzeichnis `<name>/` |
| Klasse mit `class_uri: <präfix>:schema` | Kopfknoten `rdfs:Class` | Knoten `rdfs:Class` |
| Attribute dieser Klasse | Terme mit `@type`/`@container` | Knoten `rdf:Property` |
| weitere Klassen (nur `class_uri`) | Ziel von `@type: @id` | `rdfs:range` |
| Enum mit `enum_uri` (Einheiten) | – | ein Knoten je erlaubtem Wert |

Ein Schema ohne Klasse im eigenen Namensraum (etwa ein Vokabular für
Zeitreihen) bekommt ein Vokabular, aber keinen Context.

Die Quellen nutzen immer die Basis-URLs `https://schema/v1`,
`https://type/v1` und `https://unit/v1`. Der Build ersetzt sie nach dem
Vergleich mit den Referenzen durch die URLs der Installation (`.env`).

## JSON-LD-Context

Der Context entsteht mit `gen-jsonld-context` und den Optionen
`--no-metadata --fix-multivalue-containers --xsd-anyuri-as-iri`. Ein kurzer
Nachschritt (`ifdd_model.context`) dann:

- entfernt `@vocab`, damit undefinierte Terme undefiniert bleiben und
  `ifdd-ct check` sie melden kann, und schreibt jeden Term als `präfix:term`;
- entfernt die Terme, die LinkML für Klassen schreibt;
- entfernt `@type: @id` bei eingebetteten Werten (`inlined: true`, etwa
  `QuantityValue`);
- entfernt das Präfix `linkml:`;
- ergänzt `@version: 1.1`, den Alias `type`, den Term `schemaVersion` und den
  Kopfknoten mit der Beschreibung der Klasse und der Version des Schemas.

Wertebereiche: `datetime`, `date` und die eigenen Typen `gyear`, `duration`
ergeben `@type` mit dem XSD-Datentyp; eine Klasse oder `uriorcurie` ergibt
`@type: @id`; `multivalued: true` ergibt `@container: @set`.

## Vokabular

Das Vokabular schreibt `ifdd_model.vocab`:

| Vokabular | LinkML |
|---|---|
| `rdfs:label` (en, de) | `title`, Annotation `title_de` |
| `rdfs:comment` (en, de) | `description`, Annotation `description_de` |
| `sh:order` | `rank` |
| `sh:group`, `sh:PropertyGroup` | `slot_group` eines Attributs; der genannte Slot hat `is_grouping_slot: true`, `title`, `rank` |
| `rdfs:range` | `range` (nicht bei Text und `uriorcurie`) |
| `qudt:hasQuantityKind` | Annotation `quantity_kind` |
| `qudt:applicableUnit` | Annotation `applicable_units` (IRIs, durch Leerzeichen getrennt) |
| `sh:minInclusive`, `sh:maxInclusive` | `minimum_value`, `maximum_value` |
| `qudt:hasUnit` (Term `boundsUnit`) | Einheit der Grenzen: Annotation `bounds_unit`, sonst die einzige zulässige Einheit |
| `qudt:symbol` (Einheiten) | `unit.symbol` |
| `qudt:hasQuantityKind` (Einheiten) | `unit.has_quantity_kind` |
| `skos:exactMatch` | `exact_mappings` (Klasse, Attribute, Einheiten, Größenarten) |
| `skos:closeMatch` | `close_mappings` (Klasse, Attribute, Einheiten, Größenarten) |
| `qudt:conversionMultiplier` (Einheiten) | Annotation `conversion_multiplier` (Dezimalzahl als Text) |
| `qudt:conversionOffset` (Einheiten) | Annotation `conversion_offset` (Dezimalzahl als Text) |

Bei Größenarten wird `qudt:applicableUnit` aus den Einheiten abgeleitet, die
auf sie verweisen.

Jede Einheit braucht beide Annotationen zur Umrechnung; `tests/test_units.py`
prüft das. Ein Wert in der SI-Einheit ist der Wert mal dem Faktor plus der
Verschiebung (Grad Celsius: Faktor 1, Verschiebung 273,15 zu Kelvin). Die
Zahlen werden als Text mit dem Datentyp `xsd:decimal` geschrieben, damit
`0.01` genau bleibt.

Grenzen gelten in einer Einheit, geschrieben als `qudt:hasUnit` der
Eigenschaft. Bei einer zulässigen Einheit gelten sie in dieser. Bei mehreren
nennt die Annotation `bounds_unit` eine davon (eine IRI aus
`applicable_units`); der Generator lehnt Grenzen mit mehreren Einheiten ohne
`bounds_unit` ab, ebenso `bounds_unit` ohne Grenzen. Eine Zeitreihen-API
rechnet einen Wert in diese Einheit um, bevor sie ihn mit den Grenzen
vergleicht.

`exact_mappings` nur für einen Begriff verwenden, der genau dasselbe meint,
`close_mappings` für einen sehr ähnlichen, aber nicht gleichen.

## Gruppen

`slot_group` fasst zusammengehörige Terme zusammen. Es nennt einen Slot
derselben Quelle mit `is_grouping_slot: true`:

```yaml
slots:
  provenance:
    is_grouping_slot: true
    title: Origin and history
    rank: 900
    annotations:
      title_de: Herkunft und Verlauf
classes:
  Product:
    attributes:
      origin:
        slot_group: provenance
```

Eine Gruppe ändert die Bedeutung der Daten nicht und ist kein Term des
JSON-LD-Contexts. ifdd-ui zeigt ihre Terme in einem Abschnitt, der zuerst
zugeklappt ist.
