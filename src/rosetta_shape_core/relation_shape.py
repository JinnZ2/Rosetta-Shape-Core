# SPDX-License-Identifier: CC0-1.0
"""The shape a set of relations makes. The count comes out; it is not chosen first.

Two readers. Neither has a fixed number of corners, and neither refuses a relation
because a shape is full.

    relation_shape   relations and what each depends on -> points, links, loops
    sign_states      readings on ANY number of axes -> the states that occur, and
                     which of them are one sign change apart

The 8-state cube is what ``sign_states`` gives for three axes when every sign
combination occurs. It is one example, not the rule.

A regular solid is reported only as a comparison, after the shape is known. Equal
counts do not prove it is that solid. Status: PROPOSED. Stdlib only.

Usage:
    python -m rosetta_shape_core.relation_shape     # the symbols and readings in this repo
"""
from __future__ import annotations

import math
import re
from itertools import combinations
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

SOLIDS = {(4, 6): "tetrahedron", (6, 12): "octahedron", (8, 12): "cube",
          (12, 30): "icosahedron", (20, 30): "dodecahedron"}


def _describe(points: Iterable[str], links: Iterable[Tuple[str, str]]) -> dict:
    points = sorted(points)
    links = sorted({tuple(sorted(e)) for e in links if e[0] != e[1]})
    near: Dict[str, set] = {p: set() for p in points}
    for a, b in links:
        near[a].add(b)
        near[b].add(a)
    pieces, left = 0, set(points)
    while left:
        pieces += 1
        todo = [left.pop()]
        while todo:
            for q in near[todo.pop()] & left:
                left.discard(q)
                todo.append(q)
    even = len({len(n) for n in near.values()}) == 1
    return {"points": points, "links": links, "pieces": pieces,
            "loops": len(links) - len(points) + pieces,
            "same_counts_as": SOLIDS.get((len(points), len(links))) if even and pieces == 1 else None}


def relation_shape(relations: Mapping[str, Sequence[str]]) -> dict:
    """``relations`` maps each relation to the terms it depends on.

    A term that is itself a relation links the two. A term named by two relations is
    one point, so give two different quantities two different names.

    What is counted is a simple undirected graph of the names given. It does not see
    two names for one quantity, which way a dependence runs, how many times it is
    listed, or a relation that depends on itself. Those need a reader of their own.
    """
    points = set(relations)
    links = []
    for name, terms in relations.items():
        points.update(terms)
        links += [(name, t) for t in terms]
    return _describe(points, links)


def sign_states(readings: Mapping[str, Sequence[float]]) -> dict:
    """States that occur in ``readings``, each a string of signs, one per axis.

    ``void`` lists readings with no sign on some axis: zero, or not a finite number.
    """
    if len({len(v) for v in readings.values()}) > 1:
        raise ValueError("every reading needs the same axes, in the same order")
    held: Dict[str, List[str]] = {}
    void = []
    for name, values in readings.items():
        if any(v == 0 or not math.isfinite(v) for v in values):
            void.append(name)
        else:
            held.setdefault("".join("+" if v > 0 else "-" for v in values), []).append(name)
    links = [(a, b) for a, b in combinations(held, 2) if sum(x != y for x, y in zip(a, b)) == 1]
    return {**_describe(held, links), "held": held, "void": void}


def repo_relations() -> Dict[str, List[str]]:
    """The symbols file as relations. The same letter in two symbols stays two points."""
    from rosetta_shape_core.symbols import load
    out = {}
    for sid, s in load().items():
        out[sid] = [t["what"] if re.fullmatch(r"SYM\d+", t["what"]) else f"{sid}:{t['name']}"
                    for t in s["environment"] if t["name"] != "not recorded"]
    return out


def main(argv: Optional[List[str]] = None) -> int:
    from rosetta_shape_core.state_sensor import load_inputs
    for title, s in (("symbols and what they depend on", relation_shape(repo_relations())),
                     ("stored readings, three axes", sign_states(load_inputs()))):
        print(f"{title}: {len(s['points'])} points, {len(s['links'])} links, {s['pieces']} pieces, "
              f"{s['loops']} loops, regular solid with these counts: {s['same_counts_as'] or 'none'}")
        for state, names in s.get("held", {}).items():
            print(f"  {state}  {len(names):>2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
