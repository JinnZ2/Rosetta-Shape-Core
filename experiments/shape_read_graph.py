#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""Build the link graph of Rosetta-Shape-Core and the repos wired to it,
embed it in 3D and 4D, and compare it with random graphs. Stdlib only.

The measures, controls and falsifier were committed first, in
docs/outside/shape_read_2026-12-29.md section 1 (commit 6d5b56b).

A link here is something a file states. The graph shows what the records
declare, not whether a declared link is physically true.

Usage (sibling repos cloned next to this one; missing ones are listed):
    python experiments/shape_read_graph.py --repos ..             # all results
    python experiments/shape_read_graph.py --repos .. --edges     # every edge, file:line
    python experiments/shape_read_graph.py --repos .. --samples 50
    python experiments/shape_read_graph.py --selftest

Needs Python 3.12 or later. Seed fixed; 500 control graphs take about ten minutes.
"""
import argparse
import itertools
import json
import math
import os
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict, deque
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HUB = "Rosetta-Shape-Core"
CORE_ID = re.compile(r"\b(?:FAMILY\.F(?:0[1-9]|1\d|20)|PRINCIPLE\.P(?:0[1-9]|1[0-2])"
                     r"|SHAPE\.(?:TETRA|CUBE|OCTA|ICOSA|DODECA|RELIEF))\b")
OTHER_ID = re.compile(r"\b(?:ANIMAL|PLANT|MICROBE|CRYSTAL|GEOM|STRUCT|FIELD|CONST|TEMP|PROTO|CAP"
                      r"|EMOTION|DEFENSE|REGEN|ACCESS)\.[A-Z0-9_]+\b")
BRIDGE_ID = re.compile(r"\bBRIDGE\.[A-Z_]+\b")
BRIDGE_FILE = re.compile(r"bridges/([a-z-]+)\.json")
GITHUB = re.compile(r"github\.com/JinnZ2/([A-Za-z0-9_.-]+)|^JinnZ2/([A-Za-z0-9_.-]+)$")
# Copies of another repo's files, generated listings, archived returns, and
# anything sealed, held or pre-registered: never opened by this script.
SKIP = re.compile(r"(^|/)(atlas/remote|atlas/rosetta|\.fieldcache|outside|tests_bin_landing|blind|sealed"
                  r"|held|falsifier-survey)(/|$)|(^|/)(AI_INDEX\.json|AI_NOTES\.md|FILE_LIST\.md"
                  r"|DIR_LIST\.md)$|(^|/)shape_read", re.I)
SEED = 20261229


# -- JSON with line numbers ------------------------------------------------

class Node:
    def __init__(self, value, line):
        self.value, self.line, self.keyline = value, line, {}

    def get(self, *path):
        node = self
        for part in path:
            if node is None or not isinstance(node.value, dict):
                return None
            node = node.value.get(part)
        return node

    def items(self):
        if isinstance(self.value, dict):
            return list(self.value.items())
        if isinstance(self.value, list):
            return list(enumerate(self.value))
        return []


def parse_json(text):
    space, atom = re.compile(r"\s*"), re.compile(r"[^\s,\]}]+")

    def skip(i):
        return space.match(text, i).end()

    def line(i):
        return text.count("\n", 0, i) + 1

    def value(i):
        i = skip(i)
        char, node = text[i], Node(None, line(i))
        if char == '"':
            node.value, i = json.decoder.scanstring(text, i + 1, False)
        elif char in "{[":
            close = "}" if char == "{" else "]"
            node.value = {} if char == "{" else []
            i = skip(i + 1)
            while text[i] != close:
                if char == "{":
                    at = line(i)
                    key, i = json.decoder.scanstring(text, i + 1, False)
                    node.value[key], i = value(skip(i) + 1)
                    node.keyline[key] = at
                else:
                    child, i = value(i)
                    node.value.append(child)
                i = skip(i)
                if text[i] == ",":
                    i = skip(i + 1)
            i += 1
        else:
            match = atom.match(text, i)
            node.value, i = json.loads(match.group()), match.end()
        return node, i

    return value(0)[0]


def strings(node):
    """Every string in a record, keys included, with its line."""
    if isinstance(node.value, str):
        yield node.value, node.line
    for key, child in node.items():
        if isinstance(key, str):
            yield key, node.keyline[key]
        yield from strings(child)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


# -- the graph -------------------------------------------------------------

class Graph:
    def __init__(self):
        self.type, self.edges = {}, {}

    def add(self, a, b, relation, where):
        if a != b:
            for name in (a, b):
                self.type.setdefault(name, kind(name))
            self.edges.setdefault(tuple(sorted((a, b))), []).append((relation, where))

    def simple(self, nodes=None):
        return sorted(e for e in self.edges if nodes is None or (e[0] in nodes and e[1] in nodes))


def kind(name):
    head = name.split(".")[0]
    if head in ("FAMILY", "PRINCIPLE", "SHAPE", "BRIDGE", "ITEM", "FILE", "REPO"):
        return head.lower()
    return "entity"


def repo(text):
    name = text.rstrip("/").split("/")[-1].removesuffix(".git")
    same = {"symbolic-sensor-suite": "Symbolic-sensor-suite", "rosetta-shape-core": HUB,
            "regenerative-intelligence-core": "Regenerative-Intelligence-Core",
            # two .fieldlink.json files spell this one with a hyphen; the repo has an underscore
            "biomachine-ecology": "biomachine_ecology"}
    return "REPO." + same.get(name.lower(), name)


def ontology(graph):
    for folder in ("families", "principles"):
        for name in sorted(os.listdir(os.path.join(HERE, "ontology", folder))):
            if not name.endswith(".json"):
                continue
            rel = f"ontology/{folder}/{name}"
            rec = parse_json(read(os.path.join(HERE, rel)))
            links = [(key, item) for key in ("resonates_with", "shapes", "five_field_neighbors")
                     if rec.get(key) for _, item in rec.get(key).items()]
            links += [("explore_paths", path.get("follow")) for _, path in rec.get("explore_paths").items()]
            for key, item in links:
                if item and CORE_ID.fullmatch(item.value):
                    graph.add(rec.get("id").value, item.value, key, f"{rel}:{item.line}")
    rel = "ontology/family_map.json"
    fmap = parse_json(read(os.path.join(HERE, rel)))
    shape_keys = ("primary_families", "merged_families", "secondary_families", "primary_principles",
                  "maps_to_principles")
    for table, keys in ((fmap.get("shape_profiles"), shape_keys),
                        (fmap.get("family_affinity_model", "families"), ("primary", "merged", "secondary"))):
        for owner, rec in table.items():
            for key in keys:
                node = rec.get(key)
                if node is None or not CORE_ID.fullmatch(owner):
                    continue
                for item in [node] if isinstance(node.value, str) else [n for _, n in node.items()]:
                    if isinstance(item.value, str) and CORE_ID.fullmatch(item.value):
                        graph.add(owner, item.value, key, f"{rel}:{item.line}")


def bridges(graph):
    base = os.path.join(HERE, "bridges")
    docs = {f[:-5]: parse_json(read(os.path.join(base, f))) for f in sorted(os.listdir(base)) if f.endswith(".json")}
    by_stem = {stem: doc.get("id").value for stem, doc in docs.items()}

    def targets(text):
        out = CORE_ID.findall(text) + OTHER_ID.findall(text)
        out += [b for b in BRIDGE_ID.findall(text) if b in by_stem.values()]
        return out + [by_stem[s] for s in BRIDGE_FILE.findall(text) if s in by_stem]

    def leaf_record(node):
        """A dict that is a list element, or a dict holding no further dicts."""
        return not any(isinstance(c.value, dict) or (isinstance(c.value, list) and any(
            isinstance(x.value, dict) for x in c.value)) for _, c in node.items())

    def walk(me, node, trail, rel):
        for key, child in node.items():
            path = trail + [str(key)]
            line = node.keyline.get(key, child.line)
            if key in ("repo", "source_repo") and isinstance(child.value, str):
                graph.add(me, repo(child.value), "wired_to", f"{rel}:{child.line}")
                continue
            hits = [(t, at) for text, at in strings(child) for t in targets(text)]
            if isinstance(key, str):
                hits += [(t, line) for t in targets(key)]
            if not hits and not isinstance(child.value, (dict, list)):
                continue
            is_record = isinstance(child.value, dict) and len(path) > 1 and (isinstance(key, int) or leaf_record(child))
            if is_record and hits:
                own = child.get("id")
                item = f"ITEM.{me[7:]}/{own.value if own else '/'.join(path)}"
                graph.add(me, item, "has_item", f"{rel}:{line}")
                for target, at in hits:
                    graph.add(item, target, "names", f"{rel}:{at}")
            elif isinstance(child.value, (dict, list)) and any(isinstance(x.value, (dict, list)) for _, x in child.items()):
                for target in targets(key) if isinstance(key, str) else []:
                    graph.add(me, target, "names", f"{rel}:{line}")
                walk(me, child, path, rel)
            elif key != "id":
                if isinstance(child.value, dict):
                    walk(me, child, path, rel)
                for target, at in hits:
                    graph.add(me, target, "names", f"{rel}:{at}")

    for stem, doc in docs.items():
        graph.add(by_stem[stem], "REPO." + HUB, "lives_in", f"bridges/{stem}.json:1")
        walk(by_stem[stem], doc, [], f"bridges/{stem}.json")
    # one bridge names its source repos in prose, not in a repo field
    for _, item in docs["rosetta-bridges"].get("sources").items():
        graph.add(by_stem["rosetta-bridges"], repo(item.value.split(" ")[0]), "wired_to",
                  f"bridges/rosetta-bridges.json:{item.line}")


def entities(graph):
    for name in ("entities.sample.json", "entities.geo-binary.json"):
        rel = f"ontology/{name}"
        for _, ent in parse_json(read(os.path.join(HERE, rel))).get("entities").items():
            for text, at in strings(ent):
                for target in CORE_ID.findall(text) + OTHER_ID.findall(text):
                    graph.add(ent.get("id").value, target, "entity_link", f"{rel}:{at}")


def fieldlinks(graph, repos):
    for name, root in repos.items():
        path = os.path.join(root, ".fieldlink.json")
        if os.path.exists(path):
            for text, at in strings(parse_json(read(path))):
                match = GITHUB.search(text)
                if match:
                    graph.add("REPO." + name, repo(match.group(1) or match.group(2)),
                              f"fieldlink_from:{name}", f"{name}/.fieldlink.json:{at}")


def files_naming_ids(graph, repos):
    records = re.compile(r"^(ontology/|bridges/)|^\.fieldlink\.json$")
    for name, root in repos.items():
        listed = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True, text=True, check=True)
        for rel in sorted(filter(None, listed.stdout.split("\0"))):
            path = os.path.join(root, rel)
            if SKIP.search(rel) or (name == HUB and records.search(rel)) or os.path.islink(path) \
                    or not os.path.isfile(path) or os.path.getsize(path) > 5_000_000:
                continue
            text = read(path)
            if "\0" in text:
                continue
            first = {}
            for number, row in enumerate(text.split("\n"), 1):
                for found in CORE_ID.findall(row) + [b for b in BRIDGE_ID.findall(row) if b in graph.type]:
                    first.setdefault(found, number)
            if first:
                node = f"FILE.{name}/{rel}"
                graph.add(node, "REPO." + name, "lives_in", f"{name}/{rel}:1")
                for found, number in first.items():
                    graph.add(node, found, "file_names", f"{name}/{rel}:{number}")


def build(base):
    a, b = Graph(), Graph()
    ontology(a)
    ontology(b)
    bridges(b)
    entities(b)
    names = {n[5:] for n, t in b.type.items() if t == "repo"} | {"explorative-math"}
    for text, _ in strings(parse_json(read(os.path.join(HERE, ".fieldlink.json")))):
        match = GITHUB.search(text)
        if match:
            names.add(repo(match.group(1) or match.group(2))[5:])
    repos, missing = {HUB: HERE}, []
    for name in sorted(names - {HUB}):
        path = os.path.join(base, name)
        if os.path.isdir(os.path.join(path, ".git")):
            repos[name] = path
        else:
            missing.append(name)
    fieldlinks(b, repos)
    files_naming_ids(b, repos)
    return a, b, repos, missing


# -- measures --------------------------------------------------------------

def adjacency(edges):
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    return adj


def components(nodes, adj):
    seen, out = set(), []
    for start in sorted(nodes):
        if start in seen:
            continue
        seen.add(start)
        queue, part = deque([start]), []
        while queue:
            here = queue.popleft()
            part.append(here)
            for near in adj[here]:
                if near in nodes and near not in seen:
                    seen.add(near)
                    queue.append(near)
        out.append(part)
    return sorted(out, key=len, reverse=True)


def triangles(adj):
    return sum(len(adj[a] & adj[b]) for a in adj for b in adj[a] if a < b) // 3


def jacobi(matrix):
    """All eigenvalues and eigenvectors of a small symmetric matrix."""
    n, m = len(matrix), [row[:] for row in matrix]
    v = [[float(i == j) for j in range(n)] for i in range(n)]
    for _ in range(60):
        if sum(m[i][j] ** 2 for i in range(n) for j in range(i)) < 1e-22:
            break
        for p, q in itertools.combinations(range(n), 2):
            if abs(m[p][q]) < 1e-200:
                continue
            theta = (m[q][q] - m[p][p]) / (2 * m[p][q])
            t = math.copysign(1, theta) / (abs(theta) + math.sqrt(theta * theta + 1))
            c = 1 / math.sqrt(t * t + 1)
            s = t * c
            for row in m:
                row[p], row[q] = c * row[p] - s * row[q], s * row[p] + c * row[q]
            mp, mq = m[p], m[q]
            m[p] = [c * x - s * y for x, y in zip(mp, mq)]
            m[q] = [s * x + c * y for x, y in zip(mp, mq)]
            for row in v:
                row[p], row[q] = c * row[p] - s * row[q], s * row[p] + c * row[q]
    order = sorted(range(n), key=lambda i: m[i][i])
    return [m[i][i] for i in order], [[v[r][i] for r in range(n)] for i in order]


def tridiagonal_eigenvalue(alpha, beta, which):
    """Eigenvalue number `which` (from 0), by counting sign changes and halving."""
    lo, hi = -0.01, 2.01
    for _ in range(40):
        mid, count, d = (lo + hi) / 2, 0, 1.0
        for i, a in enumerate(alpha):
            d = (a - mid - (beta[i - 1] ** 2 / d if i else 0)) or 1e-300
            count += d < 0
        lo, hi = (lo, mid) if count > which else (mid, hi)
    return (lo + hi) / 2


def spectrum(nodes, adj, vectors=False, steps=90):
    """Six lowest eigenvalues of the normalised Laplacian (Lanczos, kept orthogonal)."""
    index = {n: i for i, n in enumerate(nodes)}
    near = [[index[m] for m in adj[n]] for n in nodes]
    root = [1 / math.sqrt(len(x)) for x in near]
    total = math.sqrt(sum(len(x) for x in near))
    basis = [[math.sqrt(len(x)) / total for x in near]]  # the exact zero eigenvector
    rng = random.Random(SEED)

    def clean(vec):
        for _ in range(2):
            for old in basis:
                dot = math.sumprod(old, vec)
                vec = [x - dot * y for x, y in zip(vec, old)]
        length = math.sqrt(math.sumprod(vec, vec))
        return length, [x / length for x in vec] if length > 1e-10 else vec

    q = clean([rng.gauss(0, 1) for _ in nodes])[1]
    alpha, beta = [], []
    for _ in range(min(steps, len(nodes) - 1)):
        basis.append(q)
        scaled = [x * r for x, r in zip(q, root)]
        w = [x - r * sum([scaled[j] for j in row]) for x, r, row in zip(q, root, near)]
        alpha.append(math.sumprod(w, q))
        length, q = clean(w)
        if length < 1e-10:
            break
        beta.append(length)
    k = len(alpha)
    if not vectors:
        return [0.0] + [tridiagonal_eigenvalue(alpha, beta, i) for i in range(min(5, k))]
    values, small = jacobi([[alpha[i] if i == j else beta[min(i, j)] if abs(i - j) == 1 else 0.0
                             for j in range(k)] for i in range(k)])
    full = [[math.sumprod(col, [b[i] for b in basis[1:]]) for i in range(len(nodes))] for col in small[:5]]
    return [0.0] + values[:5], [basis[0]] + full


def betti(adj):
    """b0, b1, b2 of the clique complex, over the two-element field."""
    levels = [[(n,) for n in sorted(adj)]]
    for _ in range(3):
        levels.append([s + (n,) for s in levels[-1]
                       for n in sorted(set.intersection(*(adj[x] for x in s))) if n > s[-1]])
    ranks = [0]
    for d in range(1, 4):
        place, pivots = {s: i for i, s in enumerate(levels[d - 1])}, {}
        for simplex in levels[d]:
            col = 0
            for face in itertools.combinations(simplex, d):
                col ^= 1 << place[face]
            while col and col.bit_length() in pivots:
                col ^= pivots[col.bit_length()]
            if col:
                pivots[col.bit_length()] = col
        ranks.append(len(pivots))
    return [len(levels[d]) - ranks[d] - ranks[d + 1] for d in range(3)]


def rewire(edges, types, rng, keep_types):
    """Double edge swaps: every node keeps its degree."""
    edges, present, groups = [list(e) for e in edges], {frozenset(e) for e in edges}, defaultdict(list)
    for i, (a, b) in enumerate(edges):
        if keep_types and types[a] > types[b]:
            edges[i] = a, b = [b, a]
        groups[(types[a], types[b]) if keep_types else 0].append(i)
    where = [g for g in groups.values() for _ in g]
    for _ in range(12 * len(edges)):
        group = rng.choice(where)
        i, j = rng.choice(group), rng.choice(group)
        (a, b), (c, d) = edges[i], edges[j]
        if (not keep_types or types[a] == types[b]) and rng.random() < 0.5:
            c, d = d, c
        if len({a, b, c, d}) < 4 or frozenset((a, d)) in present or frozenset((c, b)) in present:
            continue
        present -= {frozenset((a, b)), frozenset((c, d))}
        present |= {frozenset((a, d)), frozenset((c, b))}
        edges[i], edges[j] = [a, d], [c, b]
    return edges


def measure(edges, with_betti):
    adj = adjacency(edges)
    main = components(set(adj), adj)[0]
    vals = spectrum(main, adj)
    out = {"T1 eig 2+3+4": sum(vals[1:4]), "T2 triangles": triangles(adj)}
    if with_betti:
        _, out["T3 b1"], out["T3 b2"] = betti(adj)
    out["T4 gap 6-5"] = vals[5] - vals[4]
    out.update({f"eig {i + 1}": vals[i] for i in range(1, 6)})
    out["largest part"] = len(main)
    return out


def one_control(job):
    edges, types, keep, with_betti, number = job
    return measure(rewire(edges, types, random.Random(f"{SEED}-{keep}-{number}"), keep), with_betti)


def controls(label, edges, types, samples, with_betti, pool):
    real = measure(edges, with_betti)
    print(f"\n{label}: {len({n for e in edges for n in e})} nodes, {len(edges)} edges")
    for keep, name in ((False, "N1 same degrees"), (True, "N2 same degrees and types")):
        rows = list(pool.map(one_control, [(edges, types, keep, with_betti, i) for i in range(samples)], chunksize=5))
        print(f"  against {name}, {samples} graphs")
        for key, value in real.items():
            got = sorted(r[key] for r in rows)
            low, high = got[int(0.025 * samples)], got[int(0.975 * samples)]
            verdict = "inside" if low <= value <= high else "BELOW" if value < low else "ABOVE"
            print(f"    {key:13} real {value:10.4f}   middle 95% {low:10.4f} to {high:10.4f}   {verdict}")


def kmeans(points, k, rng, tries=30):
    best = None
    for _ in range(tries):
        centres = [rng.choice(points)]
        while len(centres) < k:
            gaps = [min(math.dist(p, c) ** 2 for c in centres) for p in points]
            centres.append(rng.choices(points, gaps)[0])
        for _ in range(60):
            lab = [min(range(k), key=lambda i: math.dist(p, centres[i])) for p in points]
            new = []
            for i in range(k):
                mine = [p for p, x in zip(points, lab) if x == i]
                new.append([sum(c) / len(mine) for c in zip(*mine)] if mine else centres[i])
            if new == centres:
                break
            centres = new
        cost = sum(math.dist(p, centres[x]) ** 2 for p, x in zip(points, lab))
        if best is None or cost < best[0]:
            best = (cost, lab)
    return best[1]


def embed(label, edges, types):
    adj = adjacency(edges)
    main = components(set(adj), adj)[0]
    values, vectors = spectrum(main, adj, vectors=True, steps=160)
    print(f"\n{label}, embedding; eigenvalues 1-6:", " ".join(f"{v:.4f}" for v in values))
    for dim in (3, 4):
        points = []
        for i in range(len(main)):
            p = [vectors[k][i] for k in range(1, dim + 1)]
            size = math.hypot(*p) or 1
            points.append([x / size for x in p])
        labels = kmeans(points, dim + 1, random.Random(SEED))
        print(f"  {dim}D, {dim + 1} clusters (cluster count set by the dimension, not found)")
        for c in range(dim + 1):
            mine = sorted((n for n, x in zip(main, labels) if x == c), key=lambda n: (-len(adj[n]), n))
            print(f"    {len(mine):4} {dict(Counter(types[n] for n in mine))}: {', '.join(mine[:9])}")
    for k in range(1, 5):
        order = sorted(range(len(main)), key=lambda i: vectors[k][i] * 1 / math.sqrt(len(adj[main[i]])))
        names = [main[i] for i in order]
        print(f"  axis {k}: low {', '.join(names[:5])} | high {', '.join(names[-5:])}")


def cuts(edges):
    """Nodes whose removal splits the graph, and the piece sizes."""
    adj = adjacency(edges)
    whole, out = len(components(set(adj), adj)), []
    for node in list(adj):
        parts = components(set(adj) - {node}, adj)
        if len(parts) > whole:
            out.append((node, [len(p) for p in parts]))
    return sorted(out, key=lambda x: (x[1][0], x[0]))


# -- repo level, mutual links, and the 8-state encoding --------------------

def repo_view(graph, repos):
    pairs, wired, files = defaultdict(set), defaultdict(set), Counter()
    for (a, b), why in graph.edges.items():
        for relation, _ in why:
            if relation.startswith("fieldlink_from:"):
                pairs[(a, b)].add(relation.split(":", 1)[1])
            elif relation == "wired_to":
                bridge, name = (a, b) if a.startswith("BRIDGE.") else (b, a)
                wired[name].add(bridge)
            elif relation == "lives_in" and a.startswith("FILE."):
                files[b] += 1
    hub = "REPO." + HUB
    edges = set(pairs) | {tuple(sorted((hub, r))) for r in wired if r != hub}
    adj = adjacency(edges)
    print(f"\nRepo graph: {len(adj)} repos, {len(edges)} linked pairs, {len(repos)} repos opened")
    print("  most links:", ", ".join(f"{n[5:]} {len(adj[n])}" for n in sorted(adj, key=lambda n: (-len(adj[n]), n))[:8]))
    geo = "REPO.Geometric-to-Binary-Computational-Bridge"
    for gone in ([hub], [geo], [hub, geo]):
        parts = components(set(adj) - set(gone), adj)
        print(f"  without {' and '.join(g[5:] for g in gone)}: {len(parts)} pieces {[len(p) for p in parts]}; alone: "
              + (", ".join(p[0][5:] for p in parts if len(p) == 1) or "none"))
    for name in sorted(set(repos) - {HUB}):
        said = pairs.get(tuple(sorted(("REPO." + name, hub))), set())
        print(f"  {name}: hub names it {HUB in said or 'REPO.' + name in wired}; it names the hub in its fieldlink "
              f"{name in said}; bridges {len(wired['REPO.' + name])}; files naming an id {files['REPO.' + name]}")


def reciprocal(graph):
    said = set()
    for (a, b), why in graph.edges.items():
        for relation, at in why:
            if relation == "resonates_with":
                tail = "." + at.split("/")[-1].split("-")[0].upper()
                said.add((a, b) if a.endswith(tail) else (b, a))
    print(f"\nresonates_with: {len(said)} one-way statements; {sum((b, a) in said for a, b in said)} are returned")
    shapes = defaultdict(lambda: defaultdict(set))
    for (a, b), why in graph.edges.items():
        fam, shape = (a, b) if b.startswith("SHAPE.") else (b, a)
        if fam.startswith("FAMILY.") and shape.startswith("SHAPE."):
            for relation, _ in why:
                shapes[fam]["record" if relation == "shapes" else "map"].add(shape)
    miss = [(f, sorted(s["record"]), sorted(s["map"])) for f, s in sorted(shapes.items()) if not s["record"] <= s["map"]]
    print(f"families whose own record names a shape that the family map does not give them: {len(miss)} of {len(shapes)}")
    for fam, own, mapped in miss:
        print(f"  {fam}: record {own}, map {mapped}")


def octahedral():
    rel = "atlas/remote/geo-binary-bridge/octahedral_state_encoding.json"
    print("\n8-state encoding, as stated in", rel)
    found = []

    def hunt(node):
        for key, child in node.items():
            if key == "cartesian" and len(child.value) == 3 and all(
                    isinstance(x.value, (int, float)) for x in child.value):
                found.append((child.line, key, tuple(x.value for x in child.value)))
            hunt(child)

    hunt(parse_json(read(os.path.join(HERE, rel))))
    for row in found:
        print("  line %d: %s %s" % row)
    points = [p for _, _, p in found[:8]]
    size = [math.hypot(*p) for p in points]
    print("  smallest angle from each point to another:", [
        round(min(math.degrees(math.acos(max(-1, min(1, math.sumprod(p, q) / size[i] / size[j]))))
                  for j, q in enumerate(points) if j != i), 1) for i, p in enumerate(points)])
    for label, group in (("these 8 points", points), ("the 6 vertices", points[:6]),
                         ("the 8 face directions", list(itertools.product((1, -1), repeat=3)))):
        rays = {tuple(round(x / math.hypot(*p), 9) for x in p) for p in group}
        kept = sum({tuple(s[i] * r[perm[i]] for i in range(3)) for r in rays} == rays
                   for perm in itertools.permutations(range(3)) for s in itertools.product((1, -1), repeat=3))
        print(f"  of the 48 symmetries of the octahedron, {kept} keep {label} as a set")


def transitions():
    """Do the listed neighbours of each state differ by one Gray-code bit, as the file says?"""
    rel = "atlas/remote/geo-binary-bridge/octahedral_state_encoding.json"
    doc = json.loads(read(os.path.join(HERE, rel)))
    gray = {row["state"]: int(row["gray_code"], 2) for row in doc["states"]}
    near = {int(k): v for k, v in doc["transitions"]["adjacency"].items()}
    pairs = [(a, b) for a in near for b in near[a]]
    one = sum(bin(gray[a] ^ gray[b]).count("1") == 1 for a, b in pairs)
    back = [(a, b) for a, b in pairs if a not in near[b]]
    solid = all(set(near[a]) == set(range(6)) - {a, a ^ 1} for a in range(6))
    print(f"\nAllowed transitions in {rel}: {len(pairs)} listed; {one} change one Gray bit; not listed back {back}")
    print("  states 0-5 form the vertex graph of the octahedron:", solid)
    print("  state order 0-7-0 changes one Gray bit each step:",
          all(bin(gray[k] ^ gray[(k + 1) % 8]).count("1") == 1 for k in range(8)))


def two_charts():
    """The same 3-bit state number is given two different meanings on the
    pleasure/arousal/dominance axes: a corner (three signs) and an axis."""
    corner_file, axis_file = "src/rosetta_shape_core/_sensors.py", "data/training/pad_biology.json"
    sign = {"+": 1, "-": -1, "~": 0}
    corner, axis, sensors = {}, {}, {}
    for number, row in enumerate(read(os.path.join(HERE, corner_file)).split("\n"), 1):
        found = re.search(r'"state": (\d).*"pad": "P(.) A(.) D(.)"', row)
        if found:
            corner[int(found[1])] = (tuple(sign[found[k]] for k in (2, 3, 4)), number)
    # this file writes numbers as +0.60, which JSON does not allow
    text = re.sub(r"([:,\[]\s*)\+(\d)", r"\1\2", read(os.path.join(HERE, axis_file)))
    doc = parse_json(text)
    for _, row in doc.get("octa_pad_map", "states").items():
        words = row.get("PAD_region").value
        axis[row.get("state").value] = (tuple(1 if "+" + k in words else -1 if "-" + k in words else 0 for k in "PAD"),
                                        row.line)
    for name, row in doc.get("sensors").items():
        values = [row.get(k) for k in ("P", "A", "D")]
        if values[2] is not None and isinstance(values[2].value, str):
            values[2] = row.get("D_default")
        if all(v is not None and isinstance(v.value, (int, float)) for v in values):
            sensors[name] = (tuple(v.value for v in values), row.line)
    print(f"\nTwo readings of one state number\n  corner reading {corner_file}, axis reading {axis_file}; order P, A, D")
    for state in range(8):
        a, b = corner[state][0], axis[state][0]
        clash = any(x * y < 0 for x, y in zip(a, b))
        print(f"  state {state}: corner {a} (line {corner[state][1]}), axis {b} (line {axis[state][1]})"
              f"  {'opposite sign on ' + ''.join(k for k, x, y in zip('PAD', a, b) if x * y < 0) if clash else 'agree'}")
    empty = set(itertools.product((1, -1), repeat=3)) - {c for c, _ in corner.values()}
    print("  corners no state holds:", sorted(empty))
    for name, (point, line) in sensors.items():
        octant = tuple(1 if x > 0 else -1 for x in point)
        home = [s for s in corner if corner[s][0] == octant]
        print(f"  {name:10} {point} (line {line}): corner {octant}, state {home[0] if home else 'NONE'}")

    def flips(chart):
        return sorted((a, b) for a in chart for b in chart if a < b and any(chart[a][0])
                      and chart[a][0] == tuple(-x for x in chart[b][0]))

    print("  opposite pairs: corner", flips(corner), "axis", flips(axis), "all bits flipped", [(k, 7 - k) for k in range(4)])


def after_the_fact(graph, wiring, samples):
    """Chosen after the main run was seen, so descriptive only."""
    print("\nChosen after seeing the main run (descriptive):")
    by_map = {"primary", "merged", "secondary", "primary_families", "merged_families", "secondary_families"}
    for label, keep in (("without five_field_neighbors", lambda r: r != "five_field_neighbors"),
                        ("resonates_with only", lambda r: r == "resonates_with"),
                        ("explore_paths only", lambda r: r == "explore_paths"),
                        ("family map only", lambda r: r in by_map)):
        edges = sorted(e for e, why in graph.edges.items() if any(keep(r) for r, _ in why))
        real = measure(edges, False)
        rows = [measure(rewire(edges, graph.type, random.Random(f"{SEED}-{i}"), True), False) for i in range(samples)]
        for key in ("T1 eig 2+3+4", "T2 triangles"):
            got = sorted(r[key] for r in rows)
            print(f"  {label}, {len(edges)} edges, {key}: real {real[key]:.3f}, N2 middle 95% "
                  f"{got[int(0.025 * samples)]:.3f} to {got[int(0.975 * samples)]:.3f}")
    adj = adjacency(graph.edges)
    pairs = sorted(((sum(1 / math.log(len(adj[z])) for z in adj[x] & adj[y]), len(adj[x] & adj[y]), x, y)
                    for x, y in itertools.combinations(sorted(adj), 2) if y not in adj[x]), reverse=True)
    print("  unlinked pairs with the most shared neighbours:", "; ".join(f"{x} / {y} ({n})" for _, n, x, y in pairs
                                                                        if not (x[:5] == y[:5] == "SHAPE"))[:420])
    holders, between = defaultdict(set), set()
    for x, y in wiring.edges:
        for a, b in ((x, y), (y, x)):
            if a.startswith(("ITEM.", "BRIDGE.")):
                mine = a.split("/")[0].split(".", 1)[1]
                if b in graph.type:
                    holders[b].add(mine)
                elif b.startswith("BRIDGE.") and b[7:] != mine:
                    between.add(tuple(sorted((mine, b[7:]))))
    print("  ids by number of the 18 bridges naming them:", ", ".join(
        f"{n} {len(holders[n])}" for n in sorted(graph.type, key=lambda n: (-len(holders[n]), n))))
    print(f"  bridge-to-bridge links: {len(between)}; bridges with none:",
          sorted({n[7:] for n, t in wiring.type.items() if t == "bridge"} - {x for p in between for x in p}))


def selftest():
    cube = [(i, i ^ (1 << b)) for i in range(8) for b in range(3) if i < i ^ (1 << b)]
    octa = [(a, b) for a, b in itertools.combinations(range(6), 2) if a // 2 != b // 2]
    assert abs(spectrum(list(range(8)), adjacency(cube), vectors=True)[0][1] - 2 / 3) < 1e-6
    assert betti(adjacency(octa)) == [1, 0, 1] and triangles(adjacency(octa)) == 8
    assert betti(adjacency(cube)) == [1, 5, 0]
    assert parse_json('{"a": [1,\n {"b": "SHAPE.OCTA"}]}').get("a").value[1].get("b").line == 2
    start = octa + [(6, 0), (6, 1), (7, 2)]
    new = rewire(start, dict.fromkeys(range(8), "x"), random.Random(1), True)
    assert Counter(x for e in new for x in e) == Counter(x for e in start for x in e)
    print("selftest ok")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repos", default=os.path.dirname(HERE))
    parser.add_argument("--edges", action="store_true")
    parser.add_argument("--samples", type=int, default=500)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    a, b, repos, missing = build(args.repos)
    if args.edges:
        for (x, y), why in sorted(b.edges.items()):
            for relation, at in why:
                print(f"{x}\t{relation}\t{y}\t{at}")
        return
    print("could not open:", ", ".join(missing) or "none")
    for name, g in (("A", a), ("B", b)):
        adj = adjacency(g.edges)
        print(f"\n{name} nodes {dict(Counter(g.type.values()))}")
        print("  statements", dict(Counter(r.split(":")[0] for w in g.edges.values() for r, _ in w)))
        print("  hubs:", ", ".join(f"{n} {len(adj[n])}" for n in sorted(adj, key=lambda n: (-len(adj[n]), n))[:14]))
        print("  pieces:", [len(p) for p in components(set(adj), adj)])
        cut = cuts(g.edges)
        print(f"  single points of failure: {len(cut)};",
              "; ".join(f"{n} -> {len(s)} pieces, largest {s[0]}" for n, s in cut[:8]))
    no_files = {n for n, t in b.type.items() if t != "file"}
    no_solids = {n for n in a.type if n not in ("SHAPE.ICOSA", "SHAPE.DODECA")}
    sets = [("A ontology", a.simple(), a.type, True),
            ("A without icosahedron and dodecahedron", a.simple(no_solids), a.type, True),
            ("B wiring", b.simple(), b.type, False),
            ("B without file nodes", b.simple(no_files), b.type, False)]
    with ProcessPoolExecutor() as pool:
        for label, edges, types, with_betti in sets:
            controls(label, edges, types, args.samples, with_betti, pool)
    for label, edges, types, _ in sets:
        embed(label, edges, types)
    reciprocal(a)
    repo_view(b, repos)
    octahedral()
    transitions()
    two_charts()
    after_the_fact(a, b, args.samples)


if __name__ == "__main__":
    sys.exit(main())
