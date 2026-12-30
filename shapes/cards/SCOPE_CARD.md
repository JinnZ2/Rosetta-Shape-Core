# Scope cards: what a shape is good for, and where it stops

Added 2026-12-29. Status: PROPOSED, no outside review yet. CC0, JinnZ2.
Cards: `shapes/cards/cards.json`. Reader: `python -m rosetta_shape_core.shape_cards`, or `... cube` for one card.

The owner's words (voice, 2026-12-29):

> "there's hexagon, there's 3D hexagons, there's tesseracts, there's, you know, there's toruses. There's a whole bunch of shapes out there... Finding out where the world says those shapes work best, if you're constrained in this shape, how can you work with that? These kind of things. I mean, that's actually just a very practical reasoning toolkit."

## The template

Every shape gets the same five questions.

```text
HOLDS WHERE              where the physical world, or a proof, shows it works
BREAKS WHERE             where it stops working
LEAVES UNEXPLAINED       what it does not account for: the sign that another shape may fit better
IF CONSTRAINED TO IT     how to work inside it when you have no other choice
BETTER SHAPE CANDIDATES  what beats it, and at what
```

Then each piece gets its own anchor. The anchor is the physical quantity the claim hangs on: heat lost, load, wall length, spin. Choosing it is a decision too, so it has a scope of its own.

```text
ANCHOR           the quantity, where it means something, and where it means nothing
  SAFE           the parameters inside which the claim holds
  BREAKS         where it was shown to fail
  UNKNOWN        past that. Always VOID, with a NEXT EXPERIMENT line. It is where to look next, not a failure
```

SAFE means the claim holds inside those parameters. It never means that a structure is safe to stand on, under or in.

Example: electron spin is an anchor for a tetrahedron in certain magnetic crystals at about ten kelvin. It means nothing for a shelter, where heat loss and load are the anchors, and those two pick different outlines (cards `dome` and `cone`).

When a choice of anchor is not settled by evidence, write it as an anchor point too: what was chosen, why, and what would send you back to it. `docs/STATE_SENSOR.md` section 5, A1 to A3, shows the form. When a result does not match, go back to the anchor and test from there.

Each line carries a mark:

```text
SOURCED   a source was opened on 2026-12-29 and says it. The source is named
DERIVED   worked out from sourced lines or by plain counting. The step is written down
VOID      looked for or needed, and no source is held. Left empty on purpose
```

Rules:

- "Works best" needs a source, and needs to say best at what. No source: VOID. Never filled in from memory.
- A card is about a geometry solving a stated problem. Same outline, different problem: a different card line. See `SHAPE_SPEC.md` sections 1 to 4.
- These shapes are examples. A new one is a new card, and there is no limit on how many. No card is a reason to push a relation into a solid (`docs/STATE_SENSOR.md` section 1).
- Sources marked "abstract" or "secondary" were not read whole.

## How to use them

```text
1. write down the relations the environment needs
2. count the shape they make        python -m rosetta_shape_core.relation_shape
3. if a shape is forced on you      read its IF CONSTRAINED line
4. if something is left over        read LEAVES UNEXPLAINED, then BETTER SHAPE CANDIDATES
5. past the SAFE zone               you are in UNKNOWN: run or look up its next experiment
6. nothing fits                     write a new card; keep what is not known as VOID
```
