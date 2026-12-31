# Changelog

All notable changes to this template are documented in this file.

## [26.12.14] - 2026-12-31

- Version aligned across all ifdd-de repositories (26.12.14).
- linkml 1.12.2, rust-just 1.60.0, myst-parser 5.2.1.
- CI: apt no longer reads the Microsoft packages of the runner image, which
  sometimes answer 403; downloads are tried again.

## [26.12.13] - 2026-12-31

- Version aligned across all ifdd-de repositories (26.12.13).
- `tests/reference/README.md` names the release of the template examples
  (26.12.13: `ifdd-de/type` has the groups too).
- The examples put `origin` and the `c_*` terms into the group "Origin and
  history".
- Groups of terms: `slot_group` of an attribute becomes `sh:group` in the
  vocabulary, the slot it names (`is_grouping_slot: true`) a
  `sh:PropertyGroup` with label, description and order. The JSON-LD contexts
  do not change, nor does the vocabulary of a source without groups.

## [26.12.12] - 2026-12-13

- Version aligned across all ifdd-de repositories (26.12.12).
- Units W, kW, W·h, kW·h, V·A, kV·A, Hz, %, m, m², m³ and the quantity kinds
  active power, apparent power, energy, frequency, dimensionless ratio,
  length, area, volume, each with its QUDT match.
- Every unit carries its conversion to the SI unit: annotations
  `conversion_multiplier` and `conversion_offset`, written as
  `qudt:conversionMultiplier`/`qudt:conversionOffset` with `xsd:decimal`
  (degree Celsius: offset 273.15). The values are those of QUDT 3.5.4.
- The vocabulary carries `exact_mappings` and `close_mappings` of the class,
  its attributes and of units and quantity kinds as `skos:exactMatch` and
  `skos:closeMatch` (before only `exact_mappings` of units).
- `product`: new term `model_name` (type or model designation); descriptions
  say that products carry rated values. `function`: descriptions say that
  functions carry required values; `consumer` and `usedBy` are told apart.
- `location`: new terms `inZone` and `zoneHas` for zones that may overlap,
  apart from the tree of `isPartOf`/`hasPart`.
- Instances with own units must add both conversion annotations;
  `tests/test_units.py` of the instance checks every unit.
- Tests: units against an extract of QUDT 3.5.4 (`tests/qudt/`), generator
  of mappings and conversions, new terms; the references follow the
  examples of schema, type and unit of this release.
- The documentation test pins myst-parser 5.2.0 like the instance, so one
  environment holds both requirement files.
- Bounds of a property name their unit: `qudt:hasUnit` (vocabulary term
  `boundsUnit`), from the new annotation `bounds_unit` or, with one applicable
  unit, from that unit. The generator refuses bounds with several applicable
  units but without `bounds_unit`, `bounds_unit` without bounds and
  `bounds_unit` outside `applicable_units`. The climate example names its
  units this way.
- Instances updated from an older release keep their references (skip list):
  `just build` reports the new `qudt:hasUnit` of bounded properties as a
  difference until `just accept` takes the new output.

## [26.12.11] - 2026-12-11

- Version aligned across all ifdd-de repositories (26.12.11).
- nginx `nginx/nginx-unprivileged:1.30.9-alpine-slim` (before 1.30.8).

## [26.11.11] - 2026-11-24

### Version

- Version aligned across all ifdd-de repositories (26.11.11); this section
  also covers the web service tagged as v26.11.6.
- `ifdd_nginx_image` `nginx/nginx-unprivileged:1.30.8-alpine-slim` (was
  `nginxinc/nginx-unprivileged:1.30.6-alpine-slim`, stable branch). The image
  moved to the Docker Hub namespace `nginx`; `nginxinc` gets no newer releases
  (README of nginx/docker-nginx-unprivileged).

### Added

- Web service: the instance serves its LinkML sources read-only below
  `/v1/` (`/v1/type/<name>.yaml` as `application/yaml`, RFC 9512) with the
  upstream image `nginx-unprivileged`, like `schema`, `type` and `unit`:
  compose files for development and production, `nginx/default.conf` and
  `nginx/mime.types`, CORS on every answer, hidden files never served,
  nothing outside `/v1/`, `/healthz`. New variables `ifdd_model_host`,
  `ifdd_model_dev_port`, `ifdd_model_autoindex`, `ifdd_model_cors_origin`,
  `ifdd_model_cache_max_age`, `ifdd_model_memory_limit`,
  `ifdd_model_content_dir` and the shared `ifdd_nginx_image`,
  `ifdd_proxy_network`; new `.env` settings `IFDD_MODEL_HOST`,
  `IFDD_MODEL_CONTENT_DIR`, `IFDD_MODEL_DEV_PORT`.
- `IFDD_MODEL_CONTENT_DIR`, usually a clone of the model content repository,
  is also the source of `just`; unset or empty it is `src/linkml`.
- Tests of the instance: `tests/test_config.py` (compose and nginx, and
  nginx itself when installed), `tests/smoke.sh` (the container); the CI of
  the template checks the compose files and runs both smoke modes.

### Changed

- The pre-generation hook also checks the values of the web service. The
  slug now allows letters, digits, `_` and `-` only and must not start with
  a digit or `-` (it names the Traefik router; dots broke the labels).

### Upgrade

- Existing instances: copy `IFDD_MODEL_HOST`, `IFDD_MODEL_CONTENT_DIR` and
  `IFDD_MODEL_DEV_PORT` from `dotenv.dist` into `.env` by hand (`.env` is on
  the skip list). Without `IFDD_MODEL_CONTENT_DIR` in `.env` `just` keeps
  building from `src/linkml`.

### CI

- CI: GitHub Actions pinned to commit SHAs (version as comment),
  `persist-credentials: false` on every checkout; the same in the workflows of
  the instance.

## [26.11.1] - 2026-11-14

### Added

- cookiecutter/cruft template for the model of an IFDD installation, with
  the variables `ifdd_model_prj_name`, `ifdd_model_prj_slug` and the shared
  `ifdd_schema_url`, `ifdd_type_url`, `ifdd_unit_url`; hooks validate the
  values and create `.env`.
- LinkML sources for the example namespaces of the schema, type and unit
  templates: base, product, function, location, organisation, the domains
  breaker.grid.example.ifdd.de and maintenance.ops.example.ifdd.de, the
  time-series vocabulary climate.ops.example.ifdd.de, units and quantity
  kinds.
- Generation of the JSON-LD contexts (`gen-jsonld-context` plus
  post-processing), the type vocabularies and the unit vocabularies, first
  with base URLs and compared by meaning with reference files, then for the
  URLs of the installation.
- `just publish`: copies the generated files into the content directories
  of schema, type and unit; never deletes.
- Documentation of the namespaces (Sphinx, English and German, PlantUML
  diagrams) and operating documentation of the instance.
- CI: template test with both fixtures, template update test, instance CI.
