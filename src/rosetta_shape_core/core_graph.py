# SPDX-License-Identifier: CC0-1.0
"""Reader for core/rosetta.graph.json, the core of this repo as one web.

Everything in the file holds at once. This reader does not put it in order: it loads
the web, checks it, and prints the walk you ask for. A walk goes out in rings. All the
links in one ring are reached together, and the order they print in means nothing.

    python -m rosetta_shape_core.core_graph                      # counts
    python -m rosetta_shape_core.core_graph --check              # every link typed, conditioned, sourced
    python -m rosetta_shape_core.core_graph --find network       # which nodes mention a word
    python -m rosetta_shape_core.core_graph FAMILY.F12           # everything touching one node
    python -m rosetta_shape_core.core_graph FAMILY.F12 --rings 2 --type creates,complicates
    python -m rosetta_shape_core.core_graph FAMILY.F01 --when drive --zone SAFE,BREAKS
    python -m rosetta_shape_core.core_graph FAMILY.F20 --to GEOM.HEX    # ways between two nodes
    python -m rosetta_shape_core.core_graph --gaps               # what was not explained, and what was left behind
    python -m rosetta_shape_core.core_graph --islands            # pieces nothing here ties to the rest

Status: PROPOSED. Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "core" / "rosetta.graph.json"
ZONES = ("SAFE", "BREAKS", "UNKNOWN")
VOID = "VOID"
PROPOSED = "PROPOSED"
PINNED = re.compile(r"JinnZ2/(?P<repo>[^@]+)@(?P<commit>[0-9a-f]{7,40}):(?P<path>.+)")
RANK_WORDS = {"rank", "priority", "score", "weight", "level", "importance", "primary", "secondary"}


def load(path: Path = PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _by_id(graph: dict) -> Dict[str, dict]:
    return {x["id"]: x for x in graph["nodes"] + graph["edges"]}


def _lines(name: str, root: Path, repos: Optional[Path]) -> Optional[List[str]]:
    """The lines of a cited file. None if it cannot be opened from here.

    ``path`` is a file of this repo as it stands. ``JinnZ2/repo@commit:path`` is one commit of a
    repo: it is opened only when ``repos`` names a folder that holds the clones.
    """
    pin = PINNED.match(name)
    if not pin:
        f = root / name
        return f.read_text(encoding="utf-8").splitlines() if f.is_file() else []
    if repos is None:
        return None
    where = root if pin["repo"] == root.name else Path(repos) / pin["repo"]
    if not where.is_dir():
        return None
    got = subprocess.run(["git", "show", f"{pin['commit']}:{pin['path']}"], cwd=where, capture_output=True)
    return got.stdout.decode("utf-8").splitlines() if got.returncode == 0 else []


def check(graph: dict, root: Path = ROOT, repos: Optional[Path] = None) -> Dict[str, List[str]]:
    """``errors`` are breaks in the web. The other three are about the cited words and break nothing:
    ``moved`` to another line, ``changed`` since they were read, ``unopened`` because the repo is not here.
    With ``repos``, a citation pinned to a commit must hold exactly, so there a miss is an error.
    """
    errors: List[str] = []
    moved: List[str] = []
    changed: List[str] = []
    unopened: List[str] = []
    how, gaps, cache = graph["how_to_read"], graph["explanation_gaps"], {}
    ids = Counter(x["id"] for x in graph["nodes"] + graph["edges"])
    errors += [f"{i}: id used {n} times" for i, n in ids.items() if n > 1]

    def look(i: str, w: dict) -> None:
        name, _, line = (w.get("at") or "").rpartition(":")
        if not name or not line.isdigit() or not w.get("text"):
            errors.append(f"{i}: provenance without a line or without its words")
            return
        if name not in cache:
            cache[name] = _lines(name, root, repos)
        if cache[name] is None:
            unopened.append(f"{i}: {w['at']}")
            return
        here = [n for n, text in enumerate(cache[name], 1) if w["text"] in text]
        pin = PINNED.match(name)
        if pin and int(line) not in here:
            errors.append(f"{i}: the words are not at {w['at']}")
        elif not here:
            changed.append(f"{i}: {w['at']}")
        elif int(line) not in here:
            moved.append(f"{i}: {w['at']}, now {min(abs(n - int(line)) for n in here)} lines away")

    for x in graph["nodes"] + graph["edges"]:
        i = x["id"]
        errors += [f"{i}: '{k}' ranks it" for k in x if k.lower() in RANK_WORDS]
        errors += [f"{i}: no such gap {g}" for g in x.get("gap", []) if g not in gaps]
        prov = x.get("provenance")
        if not prov:
            errors.append(f"{i}: no provenance")
        for w in ([] if prov == PROPOSED else prov or []) + [z for zs in x.get("zones", {}).values() for z in zs]:
            look(i, w)
    for g, v in gaps.items():
        for w in v["trace"]:
            look(g, w)

    for e in graph["edges"]:
        i = e["id"]
        if e.get("type") not in how["types"]:
            errors.append(f"{i}: type {e.get('type')!r}")
        if e.get("zone") not in ZONES:
            errors.append(f"{i}: zone {e.get('zone')!r}")
        if e.get("condition_mark") not in how["condition_mark"] or e.get("basis") not in how["basis"]:
            errors.append(f"{i}: condition_mark or basis")
        cond = (e.get("condition") or "").strip()
        if not cond:
            errors.append(f"{i}: no condition")
        if (cond == VOID) != (e.get("condition_mark") == VOID):
            errors.append(f"{i}: VOID on one side only")
        if cond == VOID and e.get("zone") != "UNKNOWN":
            errors.append(f"{i}: {e.get('zone')} without a condition")
        if e.get("order") and cond == VOID:
            errors.append(f"{i}: an order with no condition")
        if not e.get("from") or not e.get("to"):
            errors.append(f"{i}: an end is empty")
        errors += [f"{i}: dangling {end}" for end in e.get("from", []) + e.get("to", []) if end not in ids or end == i]
    return {"errors": errors, "moved": moved, "changed": changed, "unopened": unopened}


def walk(graph: dict, start: Iterable[str], rings: int = 1, types: Iterable[str] = (), zones: Iterable[str] = (),
         when: str = "", along: bool = False) -> List[List[dict]]:
    """Links reached from ``start``, ring by ring. Each ring is reached all at once.

    A link that acts on a link already reached is in the next ring, and so is a link that is acted on. ``when`` keeps links whose
    condition holds that text. ``along`` follows one-way links only from 'from' to 'to'.
    """
    types, zones, when = set(types), set(zones), when.lower()
    keep = [e for e in graph["edges"] if (not types or e["type"] in types) and (not zones or e["zone"] in zones)
            and when in e["condition"].lower()]
    used: Set[str] = set(start)
    seen = used | {end for e in graph["edges"] if e["id"] in used for end in e["from"] + e["to"]}
    out = []
    for _ in range(rings):
        ring = [e for e in keep if e["id"] not in used
                and seen & set([e["id"]] + e["from"] + ([] if along and not e["both_ways"] else e["to"]))]
        if not ring:
            break
        out.append(ring)
        used |= {e["id"] for e in ring}
        seen |= {end for e in ring for end in e["from"] + e["to"]} | used
    return out


def between(graph: dict, a: str, b: str, limit: int = 6, **keep) -> List[List[dict]]:
    """The rings from ``a`` cut down to links that lie on a shortest way to ``b``. All such ways, together."""
    for n in range(1, limit + 1):
        out = walk(graph, [a], n, **keep)
        if any(b in e["from"] + e["to"] for ring in out for e in ring):
            back = walk(graph, [b], n, **keep)
            depth = {e["id"]: k for k, ring in enumerate(back) for e in ring}
            return [[e for e in ring if depth.get(e["id"], n) + k <= n - 1] for k, ring in enumerate(out)]
    return []


def touching(graph: dict, node: str) -> List[dict]:
    return (walk(graph, [node]) or [[]])[0]


def islands(graph: dict) -> List[List[str]]:
    """Sets of nodes with no way from one set to another, largest first. No file here says how they meet."""
    near: Dict[str, Set[str]] = {n["id"]: set() for n in graph["nodes"]}
    for e in graph["edges"]:
        ends = [e["id"]] + e["from"] + e["to"]
        for x in ends:
            near.setdefault(x, set()).update(ends)
    out, left = [], set(near)
    while left:
        group, todo = set(), [left.pop()]
        while todo:
            x = todo.pop()
            if x not in group:
                group.add(x)
                todo += near[x] - group
        left -= group
        out.append(sorted(x for x in group if not re.fullmatch(r"L\d+", x)))
    return sorted(out, key=len, reverse=True)


ARROW = {True: "<->", False: "->"}


def show(graph: dict, e: dict) -> str:
    known = _by_id(graph)

    def end(i: str) -> str:
        x = known[i]
        return f"{i} ({x['name']})" if "name" in x else f"[link {i}: {' + '.join(x['from'])} {x['type']} {' + '.join(x['to'])}]"

    prov = e["provenance"] if e["provenance"] == PROPOSED else ", ".join(p["at"] for p in e["provenance"])
    out = [f"{e['id']}  {' + '.join(map(end, e['from']))} {ARROW[e['both_ways']]} {e['type']} {ARROW[e['both_ways']]} "
           f"{', '.join(map(end, e['to']))}",
           f"       when: {e['condition']}", f"       {e['zone']}, {e['basis']}, {prov}"]
    out += [f"       {k.replace('_', ' ')}: {e[k]}" for k in ("order", "note", "next_experiment") if e.get(k)]
    out += [f"       EXPLANATION GAP? {g}: {graph['explanation_gaps'][g]['what']}" for g in e.get("gap", [])]
    return "\n".join(out)


def show_node(graph: dict, n: dict) -> str:
    out = [f"{n['id']}  {n['kind']}  {n['name']}", f"  {n['says']}"]
    for zone, items in n["zones"].items():
        out += [f"  {zone}: {x.get('when') or x['text']}" + (f"  [{x['text']}]" if x.get("when") not in (None, x["text"]) else "")
                for x in items]
    out += [f"  EXPLANATION GAP? {g}: {graph['explanation_gaps'][g]['what']}" for g in n.get("gap", [])]
    return "\n".join(out)


def counts(graph: dict) -> dict:
    marks = Counter(g for x in graph["nodes"] + graph["edges"] for g in x.get("gap", []))
    return {"nodes": len(graph["nodes"]), "links": len(graph["edges"]),
            "kinds": dict(Counter(n["kind"] for n in graph["nodes"])), "types": dict(Counter(e["type"] for e in graph["edges"])),
            "zones": dict(Counter(e["zone"] for e in graph["edges"])),
            "conditions": dict(Counter(e["condition_mark"] for e in graph["edges"])),
            "basis": dict(Counter(e["basis"] for e in graph["edges"])),
            "several_together": sum(len(e["from"]) > 1 for e in graph["edges"]),
            "acts_on_a_link": sum(any(re.fullmatch(r"L\d+", t) for t in e["to"]) for e in graph["edges"]),
            "marked_explanation_gap": sum(bool(x.get("gap")) for x in graph["nodes"] + graph["edges"]), "gaps": dict(marks)}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Read the core graph: check it, or take a walk through it.")
    ap.add_argument("start", nargs="*", help="node or link ids to start from")
    ap.add_argument("--rings", type=int, default=1, help="how far out to go (default 1)")
    ap.add_argument("--type", default="", help="keep these link types, comma between")
    ap.add_argument("--zone", default="", help="keep SAFE, BREAKS, UNKNOWN, comma between")
    ap.add_argument("--when", default="", help="keep links whose condition holds this text")
    ap.add_argument("--along", action="store_true", help="follow one-way links forwards only")
    ap.add_argument("--to", help="show the ways from the first start to this node")
    ap.add_argument("--find", metavar="WORD", help="nodes whose id, name or text holds a word")
    ap.add_argument("--check", action="store_true", help="every link typed, conditioned and sourced")
    ap.add_argument("--repos", type=Path, metavar="DIR", help="with --check: a folder of clones, to open what other repos are cited for")
    ap.add_argument("--gaps", action="store_true", help="what was not explained, and what was left there")
    ap.add_argument("--islands", action="store_true", help="pieces that nothing here ties to the rest")
    a = ap.parse_args(argv)
    g = load()
    known = _by_id(g)
    keep = {"types": [t for t in a.type.split(",") if t], "zones": [z.upper() for z in a.zone.split(",") if z],
            "when": a.when, "along": a.along}

    bad = [i for i in a.start + [a.to] if i and i not in known]
    bad += [t for t in keep["types"] if t not in g["how_to_read"]["types"]] + [z for z in keep["zones"] if z not in ZONES]
    if bad or (a.to and not a.start):
        print("not in the graph: " + ", ".join(bad) if bad else "--to needs a start")
        return 2
    if a.check:
        found = check(g, repos=a.repos)
        for kind, items in found.items():
            if kind != "unopened":
                for line in items:
                    print(line if kind == "errors" else f"{kind}  {line}")
        print(f"{len(g['nodes'])} nodes, {len(g['edges'])} links, {len(found['errors'])} errors. Cited words: "
              f"{len(found['moved'])} moved to another line, {len(found['changed'])} changed since they were read, "
              f"{len(found['unopened'])} in other repos and not opened (--repos opens them)")
        return 1 if found["errors"] else 0
    if a.gaps:
        marks = counts(g)["gaps"]
        for k, v in g["explanation_gaps"].items():
            print(f"{k}  {v['mark']}  on {marks.get(k, 0)}  {v['what']}")
            for t in v["trace"]:
                print(f"       left there: {t['at']}  {t['text']}")
        return 0
    if a.islands:
        body, *rest = islands(g)
        print(f"{len(body)} nodes hang together. Nothing here says how these meet them:")
        for group in rest:
            print("  " + ", ".join(f"{i} ({known[i]['name']})" for i in group))
        return 0
    if a.find:
        w = a.find.lower()
        for n in g["nodes"]:
            if w in f"{n['id']} {n['name']} {n['says']}".lower():
                print(f"{n['id']}  {n['kind']}  {n['name']}")
        return 0
    if a.start:
        if a.to:
            rings = between(g, a.start[0], a.to, **keep)
        else:
            for s in a.start:
                print(show_node(g, known[s]) if "kind" in known[s] else show(g, known[s]))
            rings = walk(g, a.start, a.rings, **keep)
        for k, ring in enumerate(rings, 1):
            print(f"\nring {k}: {len(ring)} links, all at once")
            for e in ring:
                print(show(g, e))
        if not rings:
            print("no link fits that")
        return 0
    for k, v in counts(g).items():
        print(f"{k}: {v if not isinstance(v, dict) else ', '.join(f'{n} {c}' for n, c in v.items())}")
    print(g["what"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
