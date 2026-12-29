# The 8-state code as a state sensor

Date: 2026-12-29. Status: PROPOSED, no outside review yet. CC0, JinnZ2.
Marks: OBSERVED (read from a file or a run), DERIVED (follows from those), PROPOSED (new here), VOID (nothing recorded; left empty on purpose).
Commits read: this repo 8306c18; the others are in section 7.

## 1. What it is for

The owner's words (voice, 2026-12-29):

> "these are obviously interconnected, and it's a way of utilizing different kinds of senses. Different kind of other repos as snapshots, um, for markers as of like right now. um, this is what we know right now. These equations in this certain thing, in all of these relations, uh, add to this is how you utilize emotions to generate the state, uh, uh, kind of a state sensor across all of them. I mean, that's what this is supposed to be."

The same thing in standard terms. This column is a translation, not the owner's:

| owner's words | standard term | where it is in the files |
|---|---|---|
| "different kinds of senses" | input channels | `pad_co_activation` lists in 3 bridge files, 25 records |
| "repos as snapshots... markers as of like right now" | dated observations | section 7: each repo with the commit read |
| "these equations... in all of these relations" | sensor dynamics and readout map | section 2 |
| "utilize emotions to generate the state" | sensor fusion, then quantization to 3 bits | section 2, steps 2 and 3 |
| "a state sensor across all of them" | one shared state code read over many sources | section 6 |

```text
 linked repo record ──► emotions it moves ──► mean (P, A, D) ──► 3 signs ──► 1 of 8 faces
 (a dated snapshot)     (the inputs)          (fusion)           (readout)    (the state)
                                                                     │
                              bottleneck: 3 numbers down to 3 bits ──┘
```

P, A, D are pleasure, arousal and dominance, each from -1 to 1.

## 2. The equations, and where each one runs

| step | equation | runs in |
|---|---|---|
| 1. one sensor over time | dE/dt = I - lambda K(E) + sum w tanh(E_j) + U | Emotions-as-Sensors `src/emotion_core.py:158` |
| 2. many sensors into one reading | v = mean of E_i (P_i, A_i, D_i) | same file, `pad_sum`, line 386; here `state_sensor.read_mix` |
| 3. reading into a state | n = 1[A<0] + 2[P<0] + 4[D<0] | here, `state_sensor.number` (PROPOSED as the shared readout, see section 5) |
| 4. allowed step | n to n xor 1, 2 or 4 | `octa_triple.adjacent`, and the staged move table |
| 5. opposite | 7 - n | Geometric-to-Binary `GEIS/octahedral_state.py:68` |
| 6. strength, and rate of change | sqrt(P^2 + A^2 + D^2); its change per unit time | Geometric-to-Binary `bridges/cognitive/emotion_encoder.py:85` and `:112` |
| 7. the 6 vertices | amplitudes on +P -P +A -A +D -D, summing to 1, with Shannon entropy | `src/rosetta_shape_core/_seed.py:42` |

An octahedron has 6 vertices and 8 faces. The vertices are the ends of the three emotion axes. Each face takes one end from each axis, so a face is three signs. `bridges/seed-physics-bridge.json:24` already said this.

### The emotion states are readings, not feelings

An emotion here is a sensor output: a boundary was crossed, a load is over capacity, a pattern does not match. Nothing in this repo claims that a repo, a program or a state feels anything. The owner's reason for saying so plainly: AIs kept stumbling over "this anthropomorphization aspect. And the human feeling aspect" (voice, 2026-12-29).

## 3. Every equation is a symbol, not a value

The owner's words (voice, 2026-12-29):

> "Each of those equations is supposed to be a symbol like we have in the web. They are differential equations that depends on the environment. And that has not been apparent in the Rosetta shape for that is supposed to be there, but it's apparently forgotten."

> "each of those equations, and there are billions of equations, each symbols that are to be placed in there, um, in whatever principle or whatever family that they categorize in, and in some that are unknown or don't have a place yet. That whole repo is supposed to be like that."

The convention, from here on (PROPOSED; the wording is a translation):

```text
symbol        stands for a relation, written as a rate wherever one is known
environment   every surrounding quantity the relation depends on, by name
snapshot      a number stored for it, WITH the conditions it was taken in
              asked for in other conditions, or with none recorded: it refuses
place         a family or a principle, or UNPLACED. Never forced into one
VOID          a rate, a condition or a value nobody has recorded
```

The pattern is the supply web's gap list (thermodynamic-accountability-framework, `supply_web/gaps.json`, PR 149).

**Worked example.** `data/state_sensor/symbols.json` holds 14 symbols: the equations in the files changed with this page, plus the owner's boundary signal. `python -m rosetta_shape_core.symbols` prints them.

```text
T2, how long a silicon state holds
  was      T2_OPTIMAL_MS: 166
  relation 1/T2 = G_phonon(T, strain, distance) + G_bath(silicon-29) + G_readout
  snapshot 166 ms at 300 K, 1.2% strain, 4.8 angstrom, 0.1% silicon-29
           a target set in the source model, not a measurement
  at 77 K  the reader refuses. The same model gives 433 ms there
```

- Refused with no conditions recorded: the 8 stability scores, the exploring threshold 1.5, the dipole cutoff 4.854, the SOMS threshold 3.0, and the 49 stored emotion values. The state sensor still reads those 49, and prints that their conditions are VOID.
- UNPLACED, 8 of 14: mean reading, state number, boundary-crossed signal, exploring threshold, T2, stability score, cell coupling, acceptance chance. A place is written only where a file here already states one.
- Found while doing it: the cell coupling uses the difference of two state numbers as a distance. States 0 and 4 are one step apart on the cube, and it gives them zero.

**Open, not converted:** the 80 equations in the family files, the 48 in the principle files, 13 in `bridges/mathematic-economics-bridge.json`, and the smaller sets in `ontology/access/`, `bridges/taf-wiring-bridge.json`, `bridges/thermodynamic-validation-bridge.json`, `balance.json`, `recursion.json`, `data/tri_invert_bridge.glyphs.json` and `data/semantic_suppression_model.json`. They still read as fixed statements, with no environment listed.

## 4. The eight states

`python -m rosetta_shape_core.state_sensor` prints this. "Stored readings" counts the 49 emotions in `data/state_sensor/inputs.json`.

| state | bits | P A D | one step to | opposite | stored readings | hand-written label for those signs |
|---|---|---|---|---|---|---|
| 0 | 000 | + + + | 1 2 4 | 7 | 20 | excitement/mastery |
| 1 | 001 | + - + | 0 3 5 | 6 | 10 | contentment/peace |
| 2 | 010 | - + + | 0 3 6 | 5 | 2: anger, betrayal | **VOID** |
| 3 | 011 | - - + | 1 2 7 | 4 | 0 | fatigue/resignation |
| 4 | 100 | + + - | 0 5 6 | 3 | 2: awe, longing | curiosity/vigilance |
| 5 | 101 | + - - | 1 4 7 | 2 | 0 | coherence/equilibrium |
| 6 | 110 | - + - | 2 4 7 | 1 | 10 | anger/pressure |
| 7 | 111 | - - - | 3 5 6 | 0 | 5 | shame/withdrawal |

### The empty corner: state 2

Low pleasure, high arousal, high dominance. No hand-written label covers it. Two stored readings land there, anger (-0.55, 0.80, 0.70) and betrayal (-0.65, 0.75, 0.50). The label table's own "anger/pressure" sits at state 6, one step away, with dominance low.
The label stays VOID. It is open because the label table was written by hand and never worked out from the stored numbers.

The owner's reading of anger, which this corner holds (voice, 2026-12-29, as theirs):

> "anger is a boundary infringement... when an animal or anything decides that it is a boundary has been crossed, whether that's a imagined boundary... a problem inside somebody's head because they've made a boundary without... talking to the other person... That is an internal state. Miscalibration. But if it is an actual boundary being crossed, then... That is a self-protective measure."

In standard terms: one output state, two different causes. Three signs cannot tell them apart. The stored values agree: `pad_biology.json:58` gives anger with "no real boundary violation present" as (-0.55, 0.30, 0.20), which is weaker but has the same three signs, so it is also state 2. Telling the two apart needs another input: was the boundary one that the other party had been told about? Nothing in the files records that. VOID.

## 5. Settled, and still open

The number 0 to 7 was carrying more than one table. That is where the sign flips came from.

| table | what it does | where |
|---|---|---|
| cube | number = bits = three signs, one per axis | GEIS `octahedral_state.py:18` in Geometric-to-Binary |
| axis | 0 to 5 = the largest axis (a **vertex**), 6 and 7 = pleasure and arousal together | `pad_biology.json:187`; `generate.py:444`; code in Emotions-as-Sensors, Geometric-to-Binary and AI-Consciousness-Sensors |
| label | a name and three signs, by hand; its bits do not encode its signs | `_sensors.py` `PAD_STATES`; copied in `bridges/mandala-compute-bridge.json` |

### A1. Settled: a state number is a cube corner, as in GEIS

- Decided 2026-12-29 by Claude, on evidence. The staged encoding file names `GEIS/octahedral_state.py` as its source, and that file holds the 8 corners. It is the older of the two (2025-11-03 against 2026-03-25). Geometric-to-Binary corrected its own text to "8 faces" in July 2026. `octa_triple.py` already steps by one bit, which is a cube edge.
- Alternatives: two other corner numberings exist in Geometric-to-Binary, in `Engine` (`bridges/octahedral_canon.py` translates it) and in `Silicon/octahedral_state_encoder.json` v2.0. Both are cube corners too.
- Go back to this if: a linked repo turns out to exchange state numbers in one of those other orders.

### A2. Settled: a step is one bit of the state's own bits

- Decided 2026-12-29 by Claude. The old move table had 32 moves. 14 of them change one bit of the state's bits, and 10 change one bit of its Gray code. 6 went one way only. The new table has 24 moves, both ways, and matches the code.
- Why not the Gray code column: it is a visiting order. Read down states 0 to 7 and back, it changes one bit each time.
- What the old table was: for states 0 to 5 it is the octahedron's own vertex graph, right for the axis table. No code in this repo read it except the training-text generator.
- Go back to this if: something needs to move between vertices instead of faces.

### A3. OPEN: which emotion meaning the shared number should have

Evidence does not settle this, so neither table was rewritten and no simulation behaviour changed.

- For the axis table: written first (2026-03-26, a day before the label table), and worked out from numbers by code in three other repos.
- Against it: it reads vertices, not faces, so "opposite" is 0-1, 2-3, 4-5, 6-7 and has nothing to do with the bits. Its converters also disagree: Emotions-as-Sensors and Geometric-to-Binary give different states for 8 of the 49 stored readings (abandonment, amusement, despair, fatigue, grief, joy, pride, shame).
- For the label table: `sim`, `bloom`, `explore` and `_seed` load it.
- Against it: of its 7 signed labels, 4 do not match the stored values of the emotion they name first (anger, curiosity, fatigue, coherence). No other repo carries it.
- For three signs (section 2, step 3): it is what `seed-physics-bridge.json:24` and the comment in `generate.py` say the code should be, and the only one of the three where bits, corners, steps and opposites agree. Against it: no linked repo runs it yet.
- What would settle it: run the three readouts on the same recorded sequence of readings and count how often each one makes a jump that the numbers do not. Not run.
- Until then: `PAD_STATES` carries a `corner` field, so its opposite is the opposite of its signs. Never compare a bare state number between two repos without saying which table it came from.

## 6. What the sensor reads now

`python -m rosetta_shape_core.state_sensor --bridges`. Every bridge record that lists the emotions it moves, all inputs weighted 1. DERIVED from declared lists. No record here was measured on anything.

| bridge | records read | states |
|---|---|---|
| physics encoders (Geometric-to-Binary) | 11 | 0: magnetic, sound, light, wave, chemical, consciousness. 2: electric. 6: thermal, vortex. 7: pressure. VOID: gravity |
| computation sensors (Mandala-Computing) | 8 | 0: seven of them. 1: total energy |
| truth sensors (Symbolic-sensor-suite) | 5 | 0: SMCS, ADS, SAAS. 4: MDS. 6: CPS |

- Gravity reads VOID because trust and dignity cancel exactly on arousal, so there is no sign to take.
- The emotion encoder's list is the word "all", so it is not one reading and is left out.
- **Limit:** 16 of 24 records read state 0, and so do 20 of the 49 stored readings. As it stands the readout separates little. The inputs lean positive, and averaging two emotions pulls towards the middle.
- Curiosity and excitement have the same stored values, so no readout can tell them apart.

## 7. The linked repos as dated markers

Each row is what was there on 2026-12-29. Nothing in it updates itself.

Two hubs, with different jobs. The owner's words (voice, 2026-12-29), where "the Rosetta Stone" is this repo:

> "the Rosetta Stone was supposed to be that way. But the geometric to binary was trying to explain to AIs how the Rosetta Stone can be employed in an actual cybernetic system."

As a translation: this repo is the system itself, a set of relations that move with their surroundings. Geometric-to-Binary explains how to run it with feedback and control. Neither hub is a fault to repair.

| repo | commit read | its state code |
|---|---|---|
| Geometric-to-Binary-Computational-Bridge | 230d2ca, 2026-12-29 | cube (GEIS) and axis converter |
| Emotions-as-Sensors | 1dbe312, 2026-12-16 | axis converter; source of 43 of the inputs |
| AI-Consciousness-Sensors | 631f7b0, 2026-12-29 | axis converter |
| Mandala-Computing | beaa6c9, 2026-12-28 | cube class (`geis.py`) and axis labels |
| Seed-physics | 0614863, 2026-12-16 | the 6 vertices |
| Voice-Integrity-Module | e1ba169, 2026-12-16 | declared here as the 6 vertices; no code found there |
| Symbolic-sensor-suite | b641e53, 2026-12-12 | none; read through its emotion lists |
| Sovereign-Octahedral-Mandala-Substrate-SOMS- | 0195d92, 2026-12-29 | 8 states; no emotion readout found |

No emotion-to-state readout found, so their state reading is VOID: Polyhedral-Intelligence 870c6f3, Symbolic-Defense-Protocol cb82e03, ai-human-audit-protocol debf82c, BioGrid2.0 80edff8, Regenerative-Intelligence-Core 3044339, Geometric-manifold- ed2980e, Fractal-Compass-Atlas 1c03aad, Fractal_Compass_Core 7871ac6, Universal-Redesign-Algorithm- adda617, Living-Intelligence-Database 53c65be, thermodynamic-accountability-framework a434d14, earth-systems-physics 772b012, PhysicsGuard fabeb56, AI-arena 4bc816e, Mathematic-economics 442a72b, The-Curriculum-of-Everything-Earth- c0d09d5, Shadow-Hunting d9f0510. (Found by keyword search, so an unusual name could be missed.) Biomachine-Ecology could not be opened.

### Open: links that run one way

These 11 are named in `.fieldlink.json` here, and their own link file does not name this repo back, or they have none:
AI-arena, Fractal_Compass_Core, Living-Intelligence-Database, Mathematic-economics, PhysicsGuard, Seed-physics, Shadow-Hunting, The-Curriculum-of-Everything-Earth-, Voice-Integrity-Module, earth-systems-physics, thermodynamic-accountability-framework.
A change here can be followed out to them, but not back. No other repo was changed.

### Open: same faults still upstream

- Geometric-to-Binary `mappings/octahedral_state_encoding.json` still holds the old coordinates and moves. The staged copy here is corrected, with the old values inside it. Copying it over again from upstream would undo that, and `tests/test_state_sensor.py` would then fail.
- Mandala-Computing `ONBOARDING.md:12` and `:40`, and `Mandala-octahedral.md:113`, still say 8 vertices.
- `atlas/remote/mandala/shapes.json` puts +x at polar angle 0, a third axis order. Not changed.

## 8. What this does not show

- That three signs are the right way to read emotion, or that the stored values are measurements. The source files cite papers, not data.
- That any repo's state is true of the thing it describes. It is a reading of declared lists.
- Standard term for one state code shared by unrelated kinds of source, read through emotions: VOID.
