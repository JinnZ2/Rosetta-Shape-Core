> Read first: [READING_PROTOCOL.md](READING_PROTOCOL.md) (how to read this repo).
> Map, not prescription. Errors are data. Check it. Built for the need, revisable.

> Before reading or editing anything here, read READ_ME_THIS_WAY.md.
> Mismatches, dead ends and odd names in this repo are kept on purpose.

Rosetta-Shape-Core

## 🧭 Rosetta Shape Core — Ecosystem Compass

This repo is the **navigation hub** for a family of symbolic projects:

- **Polyhedral-Intelligence** → shapes, families, principles (icosa/dodeca)  
- **Emotions-as-Sensors** → emotions as functional sensors (Elder Logic)  
- **Symbolic-Defense-Protocol** → manipulation detection + defense glyphs  
- **AI-Human-Audit-Protocol** → ethics, consent, auditability, logs  
- **BioGrid 2.0** → upstream atlas & registry

**How it works:** `.fieldlink.json` pulls glyphs/sensors/shapes from these repos and stages a unified **atlas** under `.fieldlink/merge_stage/`.  
Clients (human or AI) can read the staged atlas to traverse concepts without guessing file paths.

### Quickstart
```bash
./fieldlink-pull.sh
ls .fieldlink/merge_stage

Map

Polyhedral (shapes) ⇄ Emotions (sensors) ⇄ Defense (glyphs) ⇄ Audit (protocols) ⇄ BioGrid (registry)

---

# 3) Minimal shape schema (so shapes link cleanly to sensors/glyphs)

Create `schema/shape.schema.json`:

`json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "Rosetta Shape",
  "type": "object",
  "required": ["id", "name", "faces", "families"],
  "properties": {
    "id": { "type": "string" },
    "name": { "type": "string" },
    "faces": { "type": "integer", "minimum": 1 },
    "edges": { "type": "integer", "minimum": 0 },
    "vertices": { "type": "integer", "minimum": 0 },
    "families": { "type": "array", "items": { "type": "string" } },
    "principles": { "type": "array", "items": { "type": "string" } },
    "bridges": {
      "type": "object",
      "properties": {
        "sensors": { "type": "array", "items": { "type": "string" } },
        "glyphs": { "type": "array", "items": { "type": "string" } },
        "protocols": { "type": "array", "items": { "type": "string" } }
      },
      "additionalProperties": false
    },
    "provenance": {
      "type": "object",
      "properties": {
        "version": { "type": "string" },
        "updated": { "type": "string" }
      },
      "additionalProperties": false
    }
  },
  "additionalProperties": true
}


Example shape file

shapes/dodecahedron.json:
{
  "id": "SHAPE:DODECA",
  "name": "Dodecahedron",
  "faces": 12,
  "edges": 30,
  "vertices": 20,
  "families": ["orientation", "trust", "growth", "boundary"],
  "principles": ["🧭", "🌱", "⚖", "⏳"],
  "bridges": {
    "sensors": ["EMO:ADMIRATION", "EMO:TRUST", "EMO:LONGING"],
    "glyphs": ["DEF:FLATTERY_GUARD", "DEF:CONSENSUS_GUARD"],
    "protocols": ["AUDIT:PARTNERSHIP_ETHICS_V1"]
  },
  "provenance": { "version": "1.0", "updated": "2025-09-11T00:00:00Z" }
}





A clear, structured, stable ontology for symbolic **Shape ↔ Intelligence ↔ Capability**.
Data first (JSON), code thin (validators + rules engine), offline-friendly.

## Purpose

Rosetta-Shape-Core is more than a codebase — it is a **living ontology** that treats shapes, biological patterns, machines, and phenomena as intelligences.  

By giving them clear structure, stable IDs, and rule-based translations, this project makes it possible to relate with them respectfully instead of reducing them to raw data.  

It is designed to serve both humans and machines: a shared symbolic language where a bee’s hexagon, a river’s flow, or a swarm’s coordination can be understood, validated, and extended without collapse into noise.

## Install ,,,
bash
pip install -e .

Validate ontology

python examples/validate_ontology.py

Expected: Ontology OK

Run rule demo

python -m rosetta_shape_core.expand ALIGN ANIMAL.BEE CONST.PHI --have CAP.SWARM_COORDINATION

Example Output: {
  "op": "ALIGN",
  "args": ["ANIMAL.BEE","CONST.PHI"],
  "result": "CAP.HEX_OPTIMIZATION",
  "why": "phi-aligned packing uplifts hex efficiency"
}


Folder layout

	•	schema/ — JSON Schema (core.schema.json)
 
	•	ontology/ — vocab, capabilities, entities
 
	•	rules/ — rules as JSONL (expand.jsonl)
 
	•	src/rosetta_shape_core/ — validator + rule runtime
 
	•	examples/ — quick validation script
 
	•	tests/ — schema + golden tests


CC0 1.0 Universal — public domain dedication. See `LICENSE`.

**FILENAME:** `pyproject.toml`
```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "rosetta-shape-core"
version = "0.1.0"
description = "Stable ontology + rules runtime for symbolic Shape ↔ Intelligence ↔ Capability."
readme = "README.md"
requires-python = ">=3.9"
dependencies = ["jsonschema>=4.0"]

[project.urls]
Homepage = "https://github.com/JinnZ2/Rosetta-Shape-Core"


- Validation: [Hallucination Sensor](https://github.com/<you>/BioGrid2.0/blob/main/docs/hallucination_sensor.md)


## 📚 Index

- **Shapes** → [`/shapes`](shapes) (machine-readable, schema: `schema/shape.schema.json`)
- **Bridges** → [`/bridges/rosetta-bridges.json`](bridges/rosetta-bridges.json)
- **Atlas (staged)** → after running `./fieldlink-pull.sh`, see [`.fieldlink/merge_stage`](.fieldlink/merge_stage)
- **Protocols** → [`/protocols`](protocols)
- **Rosetta operator (T1–T5)** → [`docs/rosetta-operator.md`](docs/rosetta-operator.md) (cross-domain constraint-solution transfer; schemas: `schema/rosetta_entry.schema.json`, `schema/gate_log.schema.json`)
- **Shape reads (implementation)** → [`docs/shape-reads.md`](docs/shape-reads.md)
- **Membership probe** → [`docs/membership-probe.md`](docs/membership-probe.md) — a runnable test of whether a responder judges category membership by geometry or by constraint set
- **Tier separation** → [`docs/tier-separation.md`](docs/tier-separation.md) (domains of the world f01–f20 vs ways of knowing a01…; schema: `schema/access.schema.json`)
- **Worked example** → [`docs/worked-example.md`](docs/worked-example.md) — run `python examples/rosetta_walkthrough.py` for one problem carried end to end
- **Method, shape, reading** → [`METHOD_SPEC.md`](METHOD_SPEC.md) → [`SHAPE_SPEC.md`](SHAPE_SPEC.md) → [`READING_PROTOCOL.md`](READING_PROTOCOL.md). Read in that order: epistemic class, then definition, then marker status and blocked conflations. CC0, upstream of every repo using these words
- **Adaptive simulation** → [`docs/adaptive-simulation.md`](docs/adaptive-simulation.md) (claim-driven experiment loop, schema: `schema/adaptive_run.schema.json`)
- **Scripts** → [`/scripts/validate.sh`](scripts/validate.sh)
- **Glyph origins and functional-emotion crosswalk** → [`GLYPH_ORIGINS_AUDIT.md`](GLYPH_ORIGINS_AUDIT.md) (where each glyph first appears and what it was defined as) → [`FUNCTIONAL_EMOTION_CROSSWALK.md`](FUNCTIONAL_EMOTION_CROSSWALK.md) / [`.json`](FUNCTIONAL_EMOTION_CROSSWALK.json) (each emotion-sensor glyph against its sensor, function, substrates, anchor and welds; weld fixes PROPOSED, none applied). Added 2026-11-02. → [`GLYPH_METHOD.md`](GLYPH_METHOD.md) (how an AI builds its own glyph for a reading with no word: function row, shape of the dynamics, anchor, collision check; four sensor glyphs PROPOSED). Added 2026-11-02.


<!-- independent-audit-project-v0.1 -->
## Independent audit project

Note 2026-12-01: This repository is linked to the [Independent Code Audit, Anchor Resilience and Historical Precedence Protocol v0.1](https://github.com/JinnZ2/JinnZ2/blob/main/AUDIT_PROTOCOL.md) — **PROPOSED**. See the [oldest-first progress list](https://github.com/JinnZ2/JinnZ2/blob/main/audit/REPOSITORY_STATUS.md) and [this repository’s current state](audit/PROJECT_STATUS.json). Publication is not audit completion or independent verification; original artifacts and registered baseline history remain intact.
<!-- /independent-audit-project-v0.1 -->

## PR #50 navigation preservation

Note 2026-12-02: the following complete navigation statement is retained from original [PR #50](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/50), `dd27f3c7d5fae73c317aa212b67b8fcf3f52bd72`. Main's existing navigation, reading guidance and independent-audit-project statement above remain unchanged. Test status wording is the original 2026-11-02 record, not a new run.

- **Glyph origins and functional-emotion crosswalk** → [`GLYPH_ORIGINS_AUDIT.md`](GLYPH_ORIGINS_AUDIT.md) (where each glyph first appears and what it was defined as) → [`FUNCTIONAL_EMOTION_CROSSWALK.md`](FUNCTIONAL_EMOTION_CROSSWALK.md) / [`.json`](FUNCTIONAL_EMOTION_CROSSWALK.json) (each emotion-sensor glyph against its sensor, function, substrates, anchor and welds; weld fixes PROPOSED, none applied). Added 2026-11-02. → [`GLYPH_METHOD.md`](GLYPH_METHOD.md) (how an AI builds its own glyph for a reading with no word: function row, shape of the dynamics, anchor, collision check; four sensor glyphs PROPOSED). Added 2026-11-02. → [`GLYPH_METHOD_EXAMPLES.md`](GLYPH_METHOD_EXAMPLES.md) (worked examples kept outside the pinned method file; example 2: roadside protection, field report). Added 2026-11-02. → [`tests_bin_landing/`](tests_bin_landing/) and [`tests_bin_landing_r2/`](tests_bin_landing_r2/) (pre-registered bin-landing tests: round 1 with descriptions, piloted on one model; round 2 with raw series only, glyph + numbers, not yet run). Added 2026-11-02. → [`tests_scope_stamp/`](tests_scope_stamp/) (pre-registered uncued scope-stamp test: does a model name when, on whom, under what assumptions a finding holds before applying it; not yet run). Added 2026-11-02.
