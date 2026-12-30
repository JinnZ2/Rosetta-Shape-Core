# Shape read of Rosetta-Shape-Core and the repos wired to it, 2026-12-29

Status: PROPOSED. Written before any graph was built or embedded.

Read-only on every repo. The owner's descriptions are the owner's. No cultural glyph is described, drawn, named or interpreted here.

## 1. Written first: what I expect, and what would show there is nothing

Seen before writing this: the spec files, the fields of the 18 bridge files, `.fieldlink.json` in each repo, and the four files that state the 8-state encoding. No graph count, eigenvalue, cluster or control had been computed.
So these are not predictions, because I had already read them: the 8-state labels disagree between files; `explorative-math` names Rosetta nowhere outside an archived return; several links run one way only.

Graphs
- A, ontology: shapes, families F01-F20, principles P01-P12; edges are the links those records state.
- B, wiring: A plus bridges, the mapped items inside them (encoders and others), repos, files that name a Rosetta id, and other linked ids. An item links to the ids in its own record. Two ids in one record are not linked to each other, so no triangle is made by the counting rule.

Embedding: eigenvectors 2-4 (3D) and 2-5 (4D) of the symmetric normalised graph Laplacian, on the largest connected component.

Measures
- T1: sum of eigenvalues 2 to 4. Lower means stronger low-dimensional structure.
- T2: number of triangles.
- T3: Betti numbers b1 and b2 of the clique complex (graph A).
- T4: gap between eigenvalues 5 and 4 of the 4D cut (is a fourth axis the natural stopping place?), counting the zero eigenvalue as number 1: eigenvalue 6 minus eigenvalue 5.

Controls, 500 random graphs each
- N1: same degrees (double edge swaps).
- N2: same degrees and the same number of edges between each pair of node types. This asks whether anything is left once "families link to shapes, items link to families" is given away for free.

Expectations
- E1: B beats N1 on T1 and T2. On N2 I expect less, perhaps nothing.
- E2: in A the hubs are the icosahedron and the dodecahedron, because each record of a family or principle points at one of them. That would be a filing rule, not a discovery.
- E3: among repos the shape is close to a star around Rosetta-Shape-Core; taking it out splits the rest into at least three pieces.
- E4: the fourth axis is not special. T4 sits inside the control range.
- E5: no cluster lines up one-to-one with the five solids.

FALSIFIER: if T1 and T2 both sit inside the middle 95% of N1, on both graphs, there is no structure here beyond what a random graph with the same degrees gives, and section 3 must say so.
WEAKER FALSIFIER: if they beat N1 but not N2, the structure is only the filing scheme (which kinds of record may link to which), and must be reported as that.

---

# Results, added after the run, 2026-12-29

Section 1 is unchanged from commit 6d5b56b. Everything below was written after seeing the numbers.
Dated note on section 1: the T4 line first says "eigenvalues 5 and 4" and then "eigenvalue 6 minus eigenvalue 5". The second is the one computed (counting the zero eigenvalue as number 1).

## 2. The result in two sentences

The links between families, principles and shapes hold more structure than a random graph with the same degrees: they gather into a few tight neighbourhoods, but the fourth dimension adds nothing special and there are no holes beyond chance.
The most useful finding is in the 8-state code: two files give the same state number opposite meanings, and one corner of the cube has no state at all.

## 3. How the graph was built

- Script: `experiments/shape_read_graph.py`, Python 3.12+, stdlib only, seed 20261229, 500 random graphs per control. `--edges` prints every link statement with its file and line (3,364 of them).
- Graph A: 37 nodes, 239 links. Graph B: 943 nodes, 3,030 links, from 27 opened repos.
- A link means a file states it. It does not mean the link is physically true.
- Python imports were not traced separately. Code enters graph B only where a file names a Rosetta id.
- "Middle 95%" is the range the random graphs gave. N1 and N2 are the controls from section 1.

## 4. The expectations, scored

Falsifier: not triggered. The weaker falsifier is not triggered either. The margins are modest.

- E1, B beats N1 on both measures: WRONG on triangles. T1 is 0.311 against 0.453 to 0.850, as expected. Triangles are 3,179 against 5,041 to 5,569, fewer than N1. Against N2, B beats chance on both (T1 0.417 to 0.596; triangles 2,876 to 3,019), where I expected little.
- E2, the hubs of A are the icosahedron and dodecahedron: RIGHT (23 and 22 links). The structure does not depend on them. With both removed, T1 is 1.694 against 1.774 to 1.930, and triangles are 257 against 203 to 236.
- E3, a star around Rosetta: WRONG. There are two hubs, and Geometric-to-Binary-Computational-Bridge is the larger (35 linked repos, Rosetta 26). Without Rosetta the 42 repos fall into 3 pieces, 39 of them still together. Without Geometric-to-Binary they fall into 12.
- E4, the fourth axis is not special: RIGHT. T4 is inside the control range on every graph.
- E5, no cluster matches one solid: RIGHT.

## 5. Structures

### 5.1 Dense neighbourhoods (community structure, triadic closure)
HOLDS as structure. Graph A has T1 1.818 against 1.879 to 2.026 (N1), and 418 triangles against 359 to 398.
The groups below stay together, apart from a few members that move, when the two hub solids are removed. The method sets the number of groups; it does not find it.
- Symmetry, Geometry, Particle, Relativity, Topology. Example links: `ontology/families/f10-particle.json:25`, `ontology/families/f09-geometry.json:25`.
- Energy, Matter, Earth-Cosmos, Conservation, with the cube and tetrahedron. Example: `ontology/families/f05-energy-thermo.json:25`.
- Resonance, Flow, Life, Engineering, with the octahedron. Example: `ontology/families/f01-resonance.json:25`.
- Information, Networks, Measurement, Statistics, Consciousness. Example: `ontology/families/f12-networks.json:38`. This is the loosest group.
Capability implied: starting from one topic, reach related topics by neighbourhood and not by list order. NOT TESTED as a working tool.
After-the-fact check: the signal is strongest in the hand-written `resonates_with` links (41 triangles against 16 to 29). The map from families to solids alone looks random.

### 5.2 The fourth dimension of the graph
BREAKS as a special axis. In 4D the information group splits in two, but random graphs show the same size of step. No part was shown to connect only in 4D.
Capability implied: none from this graph.

### 5.3 Loops and cavities in the ontology (homology of the clique complex)
BREAKS as a finding. There are 0 unfilled loops and 25 enclosed cavities, both inside the random range.

### 5.4 Two connecting hubs (articulation points)
HOLDS. Example links: `.fieldlink.json:256` here, and `.fieldlink.json:35` and `:135` in Geometric-to-Binary.
Capability implied: one place from which many repos can be reached. The cost is that 11 repos are attached to the opened set only through Geometric-to-Binary.
Limit: 15 of the 42 repos were not opened, so links they declare are missing and could lower that count.

### 5.5 One-way links (non-reciprocal directed edges)
HOLDS. Rosetta names 11 opened repos whose fieldlink does not name it back, or that have no fieldlink: AI-arena, Fractal_Compass_Core, Living-Intelligence-Database, Mathematic-economics, PhysicsGuard, Seed-physics, Shadow-Hunting, The-Curriculum-of-Everything-Earth-, Voice-Integrity-Module, earth-systems-physics, thermodynamic-accountability-framework.
- Living-Intelligence-Database is read by code here (`src/rosetta_shape_core/lid_import.py:76`), so that link is built, one way.
- thermodynamic-accountability-framework names Rosetta in code text (`core/integrations/mandala_fieldlink.py:46`), but has no fieldlink.
Capability implied: a change in Rosetta can be traced outward, but not back from these repos. That return path is missing.

### 5.6 Eight states on the octahedron (cube-octahedron duality)
HOLDS as mathematics: an octahedron has 6 vertices and 8 faces, and its 8 faces match the 8 corners of a cube, which are the eight 3-bit numbers. `bridges/seed-physics-bridge.json:24` and `bridges/mandala-compute-bridge.json:17` state this correctly.
BREAKS in other places:
- "8 vertices": `CLAUDE.md:135`, `bridges/soms-bridge.json:81`, `bridges/physics-encoder-bridge.json:176`, and `ONBOARDING.md:12` in Mandala-Computing.
- The stored coordinates (`atlas/remote/geo-binary-bridge/octahedral_state_encoding.json`, lines 27 to 223) are the 6 vertices plus 2 edge directions. Only 8 of the 48 octahedral symmetries keep that set. The 8 face directions keep all 48.
Capability implied, once the coordinates are the 8 faces: rotate or reflect a state and always land on another state.

### 5.7 One number, two meanings (incompatible coordinate charts)
BREAKS. `bridges/mandala-compute-bridge.json:31` calls the shared encoding "the unification point". The files do not yet share one.
- `src/rosetta_shape_core/_sensors.py:42-49` reads a state as three signs: pleasure, arousal, dominance. `data/training/pad_biology.json:190-197` reads it as one axis, or as a diagonal.
- They give opposite signs for four of the eight states: 3 (arousal), 4 and 5 (dominance), 7 (pleasure).
- `bridges/physics-encoder-bridge.json` also has two axis orders in one file: lines 158-165 start 000 at +z, lines 186-193 start 000 at +x.
- "Opposite state" therefore has three answers. By signs: 0-3, 1-2, 4-5. By axis: 0-1, 2-3, 4-5, 6-7. By flipping all bits: 0-7, 1-6, 2-5, 3-4.
Capability implied, once one meaning is fixed: a well-defined opposite, and a state that means the same thing in every encoder.

### 5.8 The empty corner (missing octant)
HOLDS as a gap. In the three-sign reading, no state has low pleasure, high arousal and high dominance. Seven states take seven different corners, and state 6 is given no signs.
The values the repo stores for "anger" (-0.55, 0.80, 0.70; `data/training/pad_biology.json:50`) fall in that empty corner. It is the only one of the 12 stored entries that has no state there.
`bridges/mandala-compute-bridge.json:19-26` leaves two corners empty, because it gives state 7 no signs.
Capability implied: with all eight corners filled, every nonzero sign pattern has a state.

### 5.9 One-bit steps (Hamiltonian cycle on the cube graph)
HOLDS on the bits: the Gray codes for states 0 to 7, and back to 0, change one bit at each step (`octahedral_state_encoding.json`, same folder as in 5.6, `gray_code` fields).
BREAKS in the transition table of that file. Line 302 says neighbouring states differ by one Gray bit, but only 10 of the 32 listed steps (lines 249-301) do.
- For states 0 to 5 the table is the vertex graph of the octahedron, where each state has 4 neighbours. Three bits allow only 3 one-bit neighbours, so the two rules cannot both hold.
- States 6 and 7 list six neighbours that do not list them back.
Capability implied, once one rule is chosen: move through all eight states changing one thing at a time.

### 5.10 Unlinked or unnamed places
NOT TESTED as errors. These are places to look, not proven holes.
- Relativity with the dodecahedron, Information with Continuity, and Symmetry with the icosahedron each share 9 neighbours and have no direct link.
- No bridge file names Relativity (F18), Continuity (P07), Proportion (P09) or Transformation (P11).
- Topology's own record names all five solids (`ontology/families/f20-topology.json:26`). The family map's Topology entry gives only the icosahedron (`ontology/family_map.json:381-388`).
- Two declared mounts are missing on disk: `.fieldlink.json:42-43`.

### 5.11 4D geometry that is not wired in
NOT TESTED. `explorative-math` has code for higher-dimensional hypercubes and crosspolytopes (`README.md:60` there), the 4D relatives of the cube and octahedron. I found no link in either direction.
Capability implied: a computed 4D version of the state code, for example 4 bits on a hypercube. No file here defines what a fourth bit would mean.

### 5.12 What the five solids do as topic labels
Standard term: VOID. The solids join topics across fields in the records, but the graph does not show that a solid's own symmetry is the reason. I found no standard term for that role, so none is given.

## 6. What this does not establish

- It does not show that any declared link is true in physics or biology, only that it was declared.
- The clusters may reflect how one author, or the models helping, wrote the records. The random controls cannot separate that from a pattern in nature.
- `SHAPE_SPEC.md` says a shape is the constraint set, not the geometry. This note reads the geometry of the links, so it does not find a SHAPE in that sense.
- In graph B, 339 files from AI-Consciousness-Sensors, nearly all naming Information (F03), make that family look like a hub. That is a filing effect. Without file nodes, B still beats N2, by a small margin on T1 (0.312 against 0.335 to 0.542).
- Section 5.10 and the link-type checks in 5.1 were chosen after seeing the main run. The label disagreement in 5.7 was partly seen before section 1 was written.
- No repair was made or tested.

## 7. Not read

- Biomachine-Ecology: the repository was not found.
- 15 repos named only in other repos' fieldlinks were not opened, because no Rosetta bridge or fieldlink points to them.
- Skipped on purpose: blind, sealed and held folders, `tests_bin_landing/`, copied files under `atlas/remote/` when counting links, and archived outside reviews.

---

## 8. Dated correction, 2026-12-29, evening

Section 7 says Biomachine-Ecology was not found. That was my error. The repo is public as `biomachine_ecology`, with an underscore. I followed the misspelled link in `.fieldlink.json:201` and did not check the repo list. Sections 1 to 7 are left as written.

The full run was repeated with it included (commit 43ceb6d of that repo, the same 500 random graphs per control). The other repos were read as they stood in the first run.
- Graph B is now 944 nodes and 3,036 links, from 28 opened repos. Graph A does not use sibling repos and is unchanged.
- No measure in sections 4 or 5 changed its result against the controls. For B, T1 is 0.310 against 0.451 to 0.850 (N1) and 0.420 to 0.597 (N2). Triangles stay at 3,179.
- The repo links back to Rosetta (`.fieldlink.json:10` there), so it is not one of the one-way links in 5.5.
- One file there names all five solids: `fieldlink_atlas/rosetta/BRIDGE_MAP.json`, lines 10, 21, 33, 45 and 56.
- Still not opened: 15 repos named only in other repos' fieldlinks.
- Printed group membership can shift by one or two borderline members between runs, because the grouping step is not fully fixed by the seed. The measures and controls for A came out identical.

The link itself is corrected in a separate draft, pull request 65.
