# CLAUDE.md — Rosetta Shape Core

## What This Is

Symbolic ontology + rules engine. Shapes, organisms, machines, and phenomena are modeled as intelligences with home shapes, families, sensors, and growth states. JSON schemas define the contract; Python is a thin runtime for validation and rule expansion.

**Core thesis:** Physics is the guardrail, curiosity is the engine. Conservation laws don't bend — everything within them is reachable.

**The core is a graph** (2026-12-29): `core/rosetta.graph.json`. Nodes and typed links, all at once, each link with its condition, zone and source line. Nothing in it is ranked, and no link means an order unless its condition says so. Start there, walk it with `core_graph.py`, and read `core/README.md` before adding a line. What the linked repos do now is in it too, beside what the bridge files here still say.

## Quick Orientation

```
core/             The core as one web: rosetta.graph.json, how to read it, how it was first filled
schema/           JSON Schema 2020-12 (core, shape, bridge, rule, seed, ai_index, adaptive_run)
ontology/         Vocabulary, entities, capabilities, family map, principles
rules/            Expansion rules as JSONL (expand.jsonl)
shapes/           Platonic solids + emergent forms (6 shapes)
bridges/          Cross-domain bridge definitions (16 bridges)
atlas/remote/     Staged data from sibling repos (fieldlink mounts)
src/rosetta_shape_core/
  core_graph.py   Reader for core/rosetta.graph.json: check it, or print any walk through it
  rosetta.py      T1 the operator: cross-domain constraint-solution transfer
  families.py     T2 the physics base (9 families, each one physical term)
  entry.py        T3 entry schema: source → configuration → forcing → move → scope
  scope.py        T4 boundary locator: where a shape token stops producing
  gate_log.py     T5 dated record of what a name had to get past
  transfer.py     Outcomes: what happened when a move was actually carried over
  lid_import.py   Import scoped attributes from Living-Intelligence-Database as entries
  tier_check.py   Domains of the world (f01–f20) vs ways of knowing (a01…)
  holding.py      Contact log in, trajectories out — decay/circulation/ossification
  curiosity.py    Allocator: which expensive contact gets paid for, plus the offset
  shape_read.py   SHAPE = the constraint set a geometry solves (see SHAPE_SPEC.md)
  membership_probe.py  Does a responder judge by geometry or by constraint set?
  provenance.py   Where this repo's own records came from (AUTHOR/SPEC/MODEL/PUBLIC)
  gap_scan.py     3rd axis (cross-INSTANCE): 4 gap shape classes over an explanatory frame
  bloom.py        Entry point: seed → sprout → branch exploration depths
  state_sensor.py The 8-state code as a reader: emotion readings in, cube corner out (docs/STATE_SENSOR.md)
  symbols.py      Equations as symbols that depend on their environment; snapshots refuse other conditions
  relation_shape.py  The shape a set of relations makes: any number of corners, counted afterwards
  shape_cards.py  Scope cards: where each shape holds, breaks, and what beats it (shapes/cards/SCOPE_CARD.md)
  explore.py      Discovery engine (5 path types, seed physics, shadow hunting)
  expand.py       Rule engine (priority-sorted, guard-gated)
  sim.py          Multi-agent ecosystem simulation
  adaptive_sim.py Claim-driven experiments: run → test claims → agent adapts → provenance log
  discrepancy.py  Spec ambiguities as multiple-choice sweeps: options → runs → verdict
  self_audit.py   8 structural checks + 7 immutable axioms
  validator.py    Schema + referential integrity (ontology, shapes, bridges, rules, mesh)
  constraint_agent.py   Exact-fraction constraint geometry agent
  narrative_physics.py  Manipulation vs practice detection via constraint consistency
  knowledge_dna.py      Narrative provenance tracing
  first_principles_audit.py  Deep axiom verification
data/rosetta/     Entries (6 hand-written + 225 imported), observations, transfers,
                  gate log, closed gap_scan instances
tests/            930+ tests (pytest)
```

## Essential Commands

```bash
pip install -e ".[dev]"              # Install with dev tools
python -m pytest tests/              # Run all tests
python examples/validate_ontology.py # Validate schemas + refs → "Ontology OK"
python -m rosetta_shape_core.core_graph --check  # Every link typed, conditioned, sourced
python -m rosetta_shape_core.self_audit  # 8 structural checks → "CLEAN"

python -m rosetta_shape_core.bloom          # System overview
python -m rosetta_shape_core.bloom bee      # Entity neighborhood
python -m rosetta_shape_core.bloom bee --depth branch  # Full exploration
python -m rosetta_shape_core.bloom --list   # All entities

python -m rosetta_shape_core.expand ALIGN ANIMAL.BEE CONST.PHI --have CAP.SWARM_COORDINATION
python -m rosetta_shape_core.sim --ticks 10
python -m rosetta_shape_core.self_audit --json
python scripts/generate.py entity ANIMAL.OWL Owl

python -m rosetta_shape_core.adaptive_sim --model forest        # claim-driven experiment loop
python -m rosetta_shape_core.adaptive_sim --validate-log data/adaptive_sim/provenance_forest.jsonl
python -m rosetta_shape_core.discrepancy --list                  # open modelling questions
python -m rosetta_shape_core.discrepancy --id forest_update_order --seeds 8

# Rosetta operator (T1–T5) — stdlib only, selftest per module
python examples/rosetta_walkthrough.py                       # one problem, end to end
python -m rosetta_shape_core.rosetta --forcing flow,strain --dominant flow
python -m rosetta_shape_core.rosetta --source grass          # "what would X do here?"
python -m rosetta_shape_core.families --list                 # the physics base
python -m rosetta_shape_core.families --audit                # falsifier: does each decompose?
python -m rosetta_shape_core.entry --validate                # entries + forcing terms resolve
python -m rosetta_shape_core.scope --audit                   # does each entry report where it STOPS?
python -m rosetta_shape_core.scope --stops                   # is each stop measured, or only claimed?
python -m rosetta_shape_core.transfer --audit                # what the outcomes say the corpus should fix
python -m rosetta_shape_core.transfer --criterion            # error rate of the licensing criterion
python -m rosetta_shape_core.rosetta --open                  # entries whose loads nobody has named
python -m rosetta_shape_core.lid_import --lid <path> --dry-run
python -m rosetta_shape_core.scope --classify HEXAGON        # grade a shape token from its use
python -m rosetta_shape_core.gate_log --summary
python -m rosetta_shape_core.provenance --audit              # anything unmarked?
python -m rosetta_shape_core.provenance --summary            # origin counts per set
python -m rosetta_shape_core.tier_check                       # ways of knowing in the family set?
python -m rosetta_shape_core.holding --trajectories           # computed on read, never stored
python -m rosetta_shape_core.holding --gaps                   # which operator reaches which gap
python -m rosetta_shape_core.curiosity --allocate --budget 10
python -m rosetta_shape_core.shape_read --classify-shapes    # entry, or geometry note?
python -m rosetta_shape_core.shape_read --audit
python -m rosetta_shape_core.membership_probe --cases
python -m rosetta_shape_core.membership_probe --blank --seed 7 > form.json
python -m rosetta_shape_core.gap_scan --example clockwork
```

## Data Model

### Entity IDs
Dot-namespaced: `NAMESPACE.NAME` (uppercase). Example: `ANIMAL.BEE`, `SHAPE.OCTA`, `CAP.GEOMETRIC_ENCODING`.

**Namespaces** (defined in `ontology/_vocab.json`):

| Namespace | Purpose | Source |
|-----------|---------|--------|
| ANIMAL, PLANT, MICROBE, CRYSTAL | Intelligence archetypes | Rosetta |
| GEOM, STRUCT | Geometric primitives, structures | Rosetta |
| FIELD, CONST, TEMP | Fields, constants, temporal states | Rosetta |
| PROTO | Bridge protocols/interfaces | Rosetta |
| CAP | Capability tags | Rosetta |
| SHAPE | Polyhedral shape entities | Rosetta (`shapes/`) |
| EMOTION | Emotion-as-sensor archetypes | Emotions-as-Sensors |
| DEFENSE | Symbolic defense patterns | Symbolic-Defense-Protocol |
| REGEN | Regenerative patterns | Regenerative-Intelligence-Core |
| FAMILY | Equation families F01–F20 (icosahedron) — domains OF the world | Rosetta (`ontology/families/`) |
| PRINCIPLE | Principles P01–P12 (dodecahedron) | Rosetta (`ontology/principles/`) |
| ACCESS | Access modes a01… — ways of knowing. Open tier, no count implied | Rosetta (`ontology/access/`) |

### Shapes (5 Platonic + 1 emergent)

The counts below are worked examples, not limits. The shape comes out of the relations an environment needs, so the number of corners is free: `docs/STATE_SENSOR.md` section 1. Don't drop or squeeze a relation to fit a solid.

| Shape | Faces | Families | Role |
|-------|-------|----------|------|
| SHAPE.TETRA | 4 | fire, stability | Foundation, activation energy |
| SHAPE.CUBE | 6 | earth, stability | Containment, structure |
| SHAPE.OCTA | 8 | air, balance | Integration, encoding (3-bit states) |
| SHAPE.ICOSA | 20 | water, families F01–F20 | Discovery, resonance |
| SHAPE.DODECA | 12 | cosmos, principles P01–P12 | Wisdom, consciousness |
| SHAPE.RELIEF | — | emergent | FELT field recognition |

### Octahedral Encoding (SHAPE.OCTA)
8 faces → 3 bits per state (the octahedron has 6 vertices; its 8 faces are the 8 corners of the dual cube). Each state has eigenvalue triple, φ-coherence score (0.70–0.97), and three one-bit neighbours. Ground state = 000 (φ-coherence 0.97). Stability order: [0, 3, 5, 6, 7, 2, 1, 4]. Full encoding: `atlas/remote/geo-binary-bridge/octahedral_state_encoding.json`. The emotion anchor is a ladder: spin is only the first marker, advance to the gradient (level and rate) when able. What the code is for, what is settled and what is open: `docs/STATE_SENSOR.md`; reader: `python -m rosetta_shape_core.state_sensor`.

### Relationships
IS_A, USES, ALIGNS_WITH, OPERATES_IN, STRUCTURE, SENSES_IN_FIELD, MORPHOLOGY, DERIVES, EMERGES_AS, CAPABILITIZED_BY

### Rules (`rules/expand.jsonl`)
JSONL, one rule per line. Sorted by descending `priority`; first match wins. Optional `guard.requires` for capability gates. Schema: `schema/rule.schema.json`.

## Sibling Repos (via `.fieldlink.json`)

| Repo | Bridge | What it adds |
|------|--------|-------------|
| Polyhedral-Intelligence | — | Shapes, families, principles |
| Emotions-as-Sensors | rosetta-bridges | Emotions as functional sensors |
| Symbolic-Defense-Protocol | truth-sensor-bridge | Manipulation detection + defense |
| AI-Human-Audit-Protocol | rosetta-bridges | Ethics, consent, auditability |
| Living-Intelligence | living-intelligence-bridge | 67-node intelligence DB, LID↔Rosetta |
| Seed-physics | seed-physics-bridge | Deterministic expansion, physics constraints |
| AI-Arena | ai-arena-bridge | Trust mechanics, LOGOS, oracles |
| Shadow-Hunting | shadow-hunting-bridge | φ-pattern detection, equation boundaries |
| Mathematic-economics | mathematic-economics-bridge | 13 measurement equations, distortion catalog |
| **Geometric-to-Binary** | **physics-encoder-bridge** | **Octahedral encoding, GEIS, 12 domain encoders, 22-sensor suite** |
| BioGrid 2.0 | — | Upstream atlas & registry |
| Regenerative-Intelligence | — | Regenerative patterns, cycles |
| AI-Consciousness-Sensors | acs-consciousness-bridge | Consciousness co-activation |
| Fractal-Compass-Atlas | fractal-scope-bridge | Self-similarity, fractals |

## Validation Stack

1. **Schema validation** — JSON Schema 2020-12 for ontology, shapes, bridges, rules, seeds, adaptive run records
2. **Referential integrity** — all `links[*].to` resolve, bridge shape refs exist
3. **Fieldlink topology** — mount sync, source consistency, mesh reachability
4. **Self-audit** — 8 checks: physics guards, merge gates, scope, CORDYCEPS, conservation, provenance, life-bearing, use constraints
5. **7 Immutable Axioms** — ENERGY_CONSERVATION, CAUSALITY, NON_NEGATIVE, IRREVERSIBILITY, IMPERFECTION, SATURATION, AUTONOMY

## Workflows

### Add an entity
1. Add to file in `ontology/` (or create `ontology/entities.*.json`)
2. Use namespace from `_vocab.json`
3. Ensure `links[*].to` targets exist
4. Run `python examples/validate_ontology.py`
5. Optionally add rules to `rules/expand.jsonl`

### Add a shape
1. Create JSON in `shapes/` following `schema/shape.schema.json`
2. ID format: `SHAPE.NAME`
3. Required: id, name, families. Include bridges (sensors, defenses, protocols, bridge_glyphs)
4. Run `python examples/validate_ontology.py`

### Add a Rosetta entry (T3)
1. Append one JSON object to `data/rosetta/entries.jsonl`
2. `forcing_terms` must resolve to families (`families.py`); `forcing_dominant` names
   the subset that SETS the configuration — presence alone is too cheap to license transfer
3. `scope.produces` and `scope.stops` are both required; an entry that never stops is the flag
   and `provenance` is required — `{concept, record}` from AUTHOR / SPEC / MODEL / PUBLIC
4. `python -m rosetta_shape_core.entry --validate && python -m rosetta_shape_core.entry --lint`
5. `python -m rosetta_shape_core.scope --audit`
6. A shape token needs no literal/stand-in flag — add observations to
   `data/rosetta/observations.jsonl` and the failures grade the token
7. A stop starts ASSERTED, or CITED if it names the source that established it.
   Carrying the move and recording the outcome in `data/rosetta/transfers.jsonl`
   is what makes it MEASURED — evidence about the source is not evidence about the move
8. A field with no source may ship marked: OPEN / UNKNOWN / CONDITIONAL / PARTIAL /
   DUE_FOR_UPDATE. A hole is not a guess. Marking is checked both ways — OPEN on a
   filled field is an error

### Resolve a spec discrepancy
1. Add the knob to the model in `adaptive_sim.py`, defaulting to current behavior
2. `register(Discrepancy(...))` in `discrepancy.py` with an `origin` and 2+ options
3. `prefer`: `max`/`min` for a quality metric, `distinguish` when neither reading is better
4. Run `python -m rosetta_shape_core.discrepancy --id <id> --seeds 8`
5. A `tie` is a result — add seeds or write a sharper claim, don't pick by hand

### Add a sibling repo
1. Stage extracts in `atlas/remote/<repo>/` with `extracted_from` field
2. Create bridge in `bridges/<repo>-bridge.json`
3. Add source to `.fieldlink.json` with mounts, bridge ref, consent
4. Add to `merge.order`
5. Run `self_audit` (CLEAN) + `validate_ontology.py` (OK)

## Three specs at the root, read in order

| | |
|---|---|
| `METHOD_SPEC.md` | epistemic class. Read before evaluating anything here as a claim |
| `SHAPE_SPEC.md` | definition, read order, removal test |
| `READING_PROTOCOL.md` | marker status, blocked conflations |

**Constraint-set reasoning is a METHOD**, in the class of the scientific
method and dimensional analysis. A method is not falsifiable and does not
need to be — it is evaluated on yield. The falsifiable layer is the
individual read, which is why every shape entry carries a removal test.
Demanding falsifiability of the procedure is a category error; the same
objection stated against the scientific method ("it always resolves to 'the
experiment was confounded'") is visibly wrong.

## SHAPE means one thing

`SHAPE_SPEC.md` at the repo root is the definition and is upstream of every
repo in the ecosystem that uses the word. **A SHAPE is the constraint set a
geometry is a solution to** — not the geometry, not the picture, not the name
the field gave it. Point at that file rather than restating it.

Consequence for this repo: `shapes/*.json` are geometry notes (marked in the
files), `data/rosetta/shape_reads.jsonl` holds shape entries, and the
operator's `forcing_terms` are a constraint set — which is why licensing on
them is licensing on the shape rather than on the readout.

## Do Not

- Read an equation as a fixed value. It is a symbol for a relation that depends on its
  environment; name that environment, and store a number only with the conditions it was
  taken in (`docs/STATE_SENSOR.md` §3)
- Force a symbol into a family or principle. UNPLACED is a valid place
- Break JSON Schema 2020-12 compatibility
- Add entities with duplicate IDs
- Create dangling `links[*].to` references
- Put spaces in filenames
- Mix tabs and spaces in JSON files
- Remove or weaken immutable axioms
- Stage atlas data without `extracted_from` provenance
- Rename a Rosetta slug — the slug carries a content pointer *and* a record of
  which model gate it got past; renaming orphans the gate record
- Add a third-party import to the T1–T5 modules (stdlib only, phone-buildable)
- Put moral labels or intent attribution in the entry data structures
- Ship an entry, family, observation or scan instance without a `provenance`
  block — this repo demands operand provenance of what it reads, so it marks
  its own records (`python -m rosetta_shape_core.provenance --audit`)
- Read `gap_scan` as part of the operator — it is a third, cross-INSTANCE axis
- Treat an ASSERTED or CITED stop as a measured boundary — only MEASURED means a move
  was carried to it and stopped
- Fill forcing_terms or move_ported on an imported entry with a guess; mark it or leave
  it OPEN, which is the invitation
- License a transfer on a shared term that sets neither configuration (SHARED_PRESENT)
- Treat the nine seeded families as the author's set; they are SPEC-derived
  stand-ins pending it
- File a way of knowing in `ontology/families/` — f01–f20 are domains OF the
  world; a domain of representations of it is the access tier (`tier_check`)
- Ship an access entry with a null `breaks_when` — with no stated break point
  it is a preference, not an access mode
- Give the access tier a face assignment, a fixed count, or a polytope closure;
  it admits new members without restructuring, and that is the requirement
- Separate two access modes on cost alone — a01 and a03 share the signature;
  `receipt_recoverable` is the discriminator and is required when cheap+measured
- Write a trajectory into a holding record — they are computed on read, and a
  stored one is a judgement frozen at write time
- Default `decay_class` to d1, or read an unknown `referent_rate` as slow
- Allocate curiosity entirely to the flag queue; it reaches KNOWN_MISSING only,
  and the offset is what reaches an axis nothing in the record marks
- Use "shape" for a geometry. The geometry is the readout and the QUESTION;
  the shape is the constraint set it solves (`SHAPE_SPEC.md` §1)
- Call a record a shape entry without a removal test — it is a geometry note,
  and must be marked as one (`SHAPE_SPEC.md` §10)
- Read an external, heterogeneous constraint's geometry as an optimum; it is a
  transcript of terrain (§5)
- State a constraint as a cost. The measurable quantity is dissipation — work
  lost per unit delivered, in joules (SHAPE_SPEC §9)
- Demand that the METHOD be falsifiable — that is a category error; the
  removal test per read is where refutation happens (METHOD_SPEC §1)
- Raise a read's confidence on recurrence count. More instances sharing the
  geometry with no constraint set checked is not an upgrade (METHOD_SPEC §5)
- Report a disappearance as a failed pattern. It is the constraint set being
  changed; the timestamp bounds the candidates (METHOD_SPEC §3)
- Report a null over an excluded domain as absence — it is untested by
  construction (METHOD_SPEC §3)
- Run a consistency check over a shadow read's tangents and report the
  apparent conflicts. They are tangents to one boundary, not competing
  claims (METHOD_SPEC §4)
