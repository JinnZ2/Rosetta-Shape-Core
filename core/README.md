# The core, as one web

`rosetta.graph.json` is the core of this repo. Families, principles, shapes, equations as symbols,
sensors, states, anchors, encoders, linked repos: each is one node. What they do to each other is
one link each. Everything in it holds at once. Status: PROPOSED, no outside review yet.

```
            condition: a surface's total curvature is fixed
                               |
   Topology ---- complicates --+--> Geometry            one link
       |                                                its zone:  SAFE / BREAKS / UNKNOWN
       |                                                its source: file:line, and the words there
       +---- ties to ----> Matter
       +---- creates ----> closed surface ---- complicates ----> [the link  loads -> honeycomb]
                                                                  a link can act on another link
```

There is no first page. Pick a node and walk:

```bash
pip install -e .          # or: export PYTHONPATH=src
python -m rosetta_shape_core.core_graph                                    # counts
python -m rosetta_shape_core.core_graph --find network                     # where to start
python -m rosetta_shape_core.core_graph FAMILY.F12 --rings 2               # what is reached, ring by ring
python -m rosetta_shape_core.core_graph FAMILY.F20 --type complicates,creates --rings 3
python -m rosetta_shape_core.core_graph FAMILY.F01 --when drive            # by condition
python -m rosetta_shape_core.core_graph FAMILY.F20 --to GEOM.HEX           # the ways between two
python -m rosetta_shape_core.core_graph REPO.AI_ARENA --rings 2            # what a linked repo does now
python -m rosetta_shape_core.core_graph --gaps                             # what was never explained
python -m rosetta_shape_core.core_graph --islands                          # what nothing here ties in
python -m rosetta_shape_core.core_graph --check --repos ~/clones           # open every cited line
```

A ring is everything reached at the same time. The order it prints in means nothing.

## A link

| field | what it holds |
|---|---|
| `type` | `ties_to`, `complicates`, `creates`, `depends_on`, `drives`, `gives_way_to` |
| `from`, `to` | several names in `from` act together. A name in `to` can be another link |
| `both_ways` | true when neither end comes first |
| `condition` | when it holds. `VOID` when the source gives none |
| `condition_mark` | `STATED` the source's words, `READ` a reading made for this file, `VOID` |
| `zone` | `SAFE` the source says it holds then, `BREAKS` it stops then, `UNKNOWN` nobody here has shown it |
| `basis` | what stands behind it, from `SOURCED` to `VOID`. `PROPOSED` is new in this file |
| `provenance` | file and line, with the words found there |
| `order` | only when there is an order in time, and then the condition says why |
| `next_experiment` | what would settle it |

`SAFE` is about the link. It never says a structure is safe to stand on, under or in.

## EXPLANATION GAP?

Where the repo's text reads smaller, more two-sided or more in-a-row than the thing it is about,
the node or link carries a `gap`. It was probably not explained, or the model writing it was not
ready. Each gap is written once, with what was left behind at that spot. A gap is not filled by
guessing. Whoever can explain it writes it, with a source, and the mark comes off.

## The linked repos

The other repos moved on faster than this one's words for them. So what a linked repo does is
taken from that repo's own files at a named commit (`NOW.*` nodes), and a link says what this
repo still says instead (gap G18). Only a few files in each were read. A difference that is not
listed was not looked for: it does not mean the two agree. `Biomachine-Ecology` could not be read.

## To add or change

Edit `rosetta.graph.json` by hand, one line per node or link. Give a condition or `VOID`, a zone,
and where it comes from. Do not add a rank, a score or a weight: the check refuses them. Change a
line rather than erase what it said: `note` is for that. Then:

```bash
python -m rosetta_shape_core.core_graph --check
python -m pytest tests/test_core_graph.py
```

When a cited page is edited, the check says which words moved or changed. That is news, not an error.

`extract_2026-12-29.py`, `readings_2026-12-29.txt` and `linked_repos_2026-12-29.jsonl` are the
record of how the file was first filled. They are not needed to use it.
