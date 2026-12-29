#!/usr/bin/env python3
# SPDX-License-Identifier: CC0-1.0
"""How rosetta.graph.json was first filled. Kept as a record, run once on 2026-12-29.

After that day the graph file is the core and is edited by hand, one line per link.
Running this again overwrites hand edits, so it refuses unless told where to write:

    python core/extract_2026-12-29.py somewhere-else.json

It reads what the repo already says, gives every link the file and line it came from,
and takes the type and condition of the explore_paths links from readings_2026-12-29.txt,
which were read one by one. What each linked repo does now is in linked_repos_2026-12-29.jsonl,
read by hand from that repo's own files at the commit named there. Nothing is filled in where
a file is silent: that is VOID.

It needs the linked repos cloned side by side, at those commits, to look up line numbers:

    REPOS=/path/to/clones python core/extract_2026-12-29.py somewhere-else.json

Stdlib only.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-29"
_files = {}


def lines(path):
    if path not in _files:
        _files[path] = (ROOT / path).read_text(encoding="utf-8").splitlines()
    return _files[path]


def data(path):
    return json.loads("\n".join(lines(path)))


def esc(text):
    return json.dumps(text, ensure_ascii=False)[1:-1]


def at(path, text, after=None, keep=130):
    """{'at': file:line, 'text': words on that line}. Fails if the words are not there."""
    needles = {text, esc(text)}
    start = 0
    for a in ([after] if isinstance(after, str) else after or []):
        start = next(i for i in range(start, len(lines(path))) if a in lines(path)[i])
    for i in range(start, len(lines(path))):
        for n in needles:
            if n in lines(path)[i]:
                return {"at": f"{path}:{i + 1}", "text": (n if len(n) <= keep else n[:keep].rsplit(" ", 1)[0])}
    raise LookupError(f"{path}: {text[:80]!r}")


REPOS = Path(os.environ.get("REPOS", "/tmp/repos"))
WAS = "8306c18"  # this repo's main on 2026-12-29: what it said before anything was changed
_there = {}


def pinned(repo, commit, path, text):
    """The same for a file of a linked repo, or of this one, at one commit."""
    key = (repo, commit, path)
    if key not in _there:
        cwd = ROOT if repo == "Rosetta-Shape-Core" else REPOS / repo
        _there[key] = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=cwd, capture_output=True, check=True,
                                     encoding="utf-8").stdout.splitlines()
    i = next(i for i, l in enumerate(_there[key]) if text in l)
    return {"at": f"JinnZ2/{repo}@{commit}:{path}:{i + 1}", "text": text}


def commit(name):
    """The commit docs/STATE_SENSOR.md section 7 names for a repo, or None."""
    got = re.search(re.escape(name) + r"(?: \|)? ([0-9a-f]{7})\b", "\n".join(lines("docs/STATE_SENSOR.md")))
    return got[1] if got else None


def first(text):
    return re.split(r"(?<=[.])\s", text)[0].rstrip(".")


def slug(text):
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")[:48]


nodes, edges = {}, []


def node(nid, kind, name, where, says=None, safe=(), breaks=(), unknown=(), gap=(), **more):
    if nid in nodes:
        return nid
    n = {"id": nid, "kind": kind, "name": name, "says": says or "VOID",
         "zones": {"safe": list(safe), "breaks": list(breaks), "unknown": list(unknown)},
         "provenance": where if isinstance(where, list) or where == "PROPOSED" else [where]}
    n.update({k: v for k, v in more.items() if v})
    if gap:
        n["gap"] = list(gap)
    nodes[nid] = n
    return nid


def edge(type_, a, b, condition, zone, where, basis, both=False, mark="STATED", gap=(), note=None, **more):
    e = {"id": f"L{len(edges) + 1:04d}", "type": type_,
         "from": [a] if isinstance(a, str) else list(a), "to": [b] if isinstance(b, str) else list(b),
         "both_ways": both, "condition": condition or "VOID", "condition_mark": mark if condition else "VOID",
         "zone": zone, "basis": basis,
         "provenance": where if isinstance(where, list) or where == "PROPOSED" else [where]}
    e.update({k: v for k, v in more.items() if v})
    if note:
        e["note"] = note
    if gap:
        e["gap"] = list(gap)
    edges.append(e)
    return e["id"]


# ── families, principles, access modes ───────────────────────────────────────
tier = {}
for sub, letter in (("families", "f"), ("principles", "p"), ("access", "a")):
    for p in sorted((ROOT / "ontology" / sub).glob(f"{letter}[0-9]*.json")):
        path = f"ontology/{sub}/{p.name}"
        d = data(path)
        nid = d.get("rosetta_id") or d["id"]
        tier[nid.split(".")[1]] = (nid, path, d)
        says = d.get("core_insight") or d["operation"]
        breaks = [dict(at(path, n["pattern"]), when=n["diagnosis"]) for n in d.get("noise_signature", [])]
        bw = d.get("breaks_when") or []
        breaks += [dict(at(path, b), when=b) for b in ([bw] if isinstance(bw, str) else bw)]
        unknown = [at(path, q["question"]) for q in d.get("open_questions", [])]
        vo = d.get("valid_on") or []
        safe = [dict(at(path, v), when=v) for v in ([vo] if isinstance(vo, str) else vo)]
        node(nid, {"f": "family", "p": "principle", "a": "access"}[letter], d["name"], at(path, says, keep=60),
             says=says, safe=safe, breaks=breaks, unknown=unknown)
for c in data("ontology/access/_candidates.json")["candidates"]:
    node("ACCESS." + c["id"].upper(), "access", c["name"], at("ontology/access/_candidates.json", c["sketch"]),
         says=c["sketch"], gap=["G13"])

covered = set()
for row in (ROOT / "core/readings_2026-12-29.txt").read_text(encoding="utf-8").splitlines():
    if not row or row.startswith("#"):
        continue
    recs, ends, type_, zone, cond, note = row.split("|")
    where, silent = [], False
    for rec in recs.split(","):
        src, follow = rec.split(":")
        nid, path, d = tier[src]
        p = next(x for x in d["explore_paths"] if x["follow"].endswith("." + follow))
        silent = silent or not p.get("why")
        where.append(at(path, p.get("why") or p["question"]))
    both = "~" in ends
    a, b = re.split("[~>]", ends)
    a, b = tier[a][0], tier[b][0]
    covered.add(frozenset((a, b)))
    edge(type_, a, b, cond, zone, where, "STATED", both, "READ", ["G01"] if silent else [], note)

bare = {}
for nid, path, d in tier.values():
    for other in d.get("resonates_with", []):
        bare.setdefault(frozenset((nid, other)), []).append((nid, other, path))
for pair, said in bare.items():
    if pair in covered:
        continue
    if "PRINCIPLE.P15" in pair:
        node("PRINCIPLE.P15", "missing", "VOID", at(said[0][2], '"PRINCIPLE.P15"'), gap=["G04"])
    gap = "G03" if len(pair) == 1 else "G04" if "PRINCIPLE.P15" in pair else "G01"
    a, b = said[0][0], said[0][1]
    edge("ties_to", a, b, None, "UNKNOWN", [at(p, f'"{o}"', '"resonates_with"') for _, o, p in said], "STATED",
         both=True, gap=[gap])

for field, members in data("ontology/index.json")["families"]["five_fields"].items():
    n = node("FIVE_FIELD." + field.upper(), "group", field, at("ontology/index.json", f'"{field}"', '"five_fields"'), gap=["G02"])
    for m in members:
        edge("ties_to", m, n, None, "UNKNOWN", at(tier[m.split(".")[1]][1], f'"five_field": "{field}"'), "STATED",
             both=True, gap=["G02"])

# ── the nine physical terms, the six hand-written entries, the shape reads ───
FAM = "src/rosetta_shape_core/families.py"
sys.path.insert(0, str(ROOT / "src"))
from rosetta_shape_core.families import SEED_FAMILIES  # noqa: E402
from rosetta_shape_core.state_sensor import number  # noqa: E402

for f in SEED_FAMILIES:
    node("TERM." + f.id, "term", f.id.lower().replace("_", " "), at(FAM, f.term), says=f.term, gap=["G05"])
for term, fam, why in (("RESONANCE", "FAMILY.F01", "a driven system peaks near a natural frequency"),
                       ("FLOW", "FAMILY.F02", "mass and momentum move in bulk"),
                       ("THERMAL_EXCHANGE", "FAMILY.F05", "energy moves because of a temperature difference"),
                       ("PHASE", "FAMILY.F08", "state reorganizes at a critical value"),
                       ("STRAIN", "FAMILY.F11", "a body deforms under load"),
                       ("GRAVITY_LOAD", "FAMILY.F07", "a mass carries its own weight")):
    edge("ties_to", "TERM." + term, fam, why, "UNKNOWN", "PROPOSED", "PROPOSED", True, "READ", ["G05"])

ENT = "data/rosetta/entries.jsonl"
measured = {}
for i, l in enumerate(lines("data/rosetta/transfers.jsonl")):
    t = json.loads(l)
    if t.get("confirms_stop") and t.get("from_entry"):
        measured[(t["from_entry"], t["confirms_stop"])] = at("data/rosetta/transfers.jsonl", t["broke_at"])
for l in lines(ENT):
    d = json.loads(l)
    nid = node(d["id"], "entry", d["source_system"], at(ENT, d["source_system"]), says=d["move_ported"])
    made = edge("creates", ["TERM." + t for t in d["forcing_dominant"]], nid, "; ".join(d["scope"]["produces"]), "SAFE",
                at(ENT, d["scope"]["produces"][0], f'"{d["id"]}"'), "ASSERTED")
    for t in d["forcing_terms"]:
        if t not in d["forcing_dominant"]:
            edge("ties_to", "TERM." + t, nid, "the load is present and does not set the form", "SAFE",
                 at(ENT, '"forcing_terms": ', f'"{d["id"]}"'), "ASSERTED", mark="READ")
    for s in d["scope"]["stops"]:
        got = measured.get((d["id"], s["id"]))
        stop = node(f"CIRCUMSTANCE.{d['id'].split('.')[1]}.{s['id'].upper()}", "circumstance", s["id"].replace("_", " "),
                    at(ENT, s["says"]), says=s["says"])
        edge("complicates", stop, made, s["says"], "BREAKS", [at(ENT, s["says"])] + ([got] if got else []),
             "MEASURED" if got else "ASSERTED")
        if s["id"] == "closed_surface":
            edge("creates", "FAMILY.F20", stop, "the surface is closed: its Euler characteristic is fixed", "SAFE",
                 at(ENT, s["says"]), "ASSERTED", mark="READ")

READS = "data/rosetta/shape_reads.jsonl"
for l in lines(READS):
    d = json.loads(l)
    nid = node(d["id"], "geometry", d["geometry"], at(READS, d["geometry"]), says=d["solving_for"])
    names = [node("CONSTRAINT." + slug(c["name"]), "constraint", c["name"], at(READS, c["name"])) for c in d["constraints"]]
    edge("creates", names, nid, d["solving_for"], "SAFE", at(READS, d["solving_for"]),
         "DERIVED" if d["status"] == "tested" else "ASSERTED")
    r = d["removal_test"]
    ran = r["result"] != "unrun"
    edge("creates", names, nid, f"{r['constraint']} is absent: {r['absent_in']}. Seen there: {r['observed_form']}",
         "BREAKS" if ran else "UNKNOWN", at(READS, r["absent_in"]), "DERIVED" if ran else "ASSERTED")
    edge("complicates", names, nid, "across levels of scale: " + d["scale_index"]["across_levels"], "UNKNOWN",
         at(READS, d["scale_index"]["characteristic_scale"]), "ASSERTED")

# ── shapes: files, words, scope cards ────────────────────────────────────────
CARDS = "shapes/cards/cards.json"
CARD_ID = {"triangle": "GEOM.TRI", "hexagon": "GEOM.HEX", "tetrahedron": "SHAPE.TETRA", "cube": "SHAPE.CUBE",
           "octahedron": "SHAPE.OCTA", "dodecahedron": "SHAPE.DODECA", "icosahedron": "SHAPE.ICOSA",
           "hexagonal_prism": "SHAPE.HEX_PRISM"}
EXTRA = {"SHAPE.HEX_PENT_CAGE": ("hexagon", "Closed shell: hexagons with twelve pentagons."),
         "SHAPE.WEAIRE_PHELAN": ("hexagonal_prism", "Weaire-Phelan structure"),
         "SHAPE.OCTET_TRUSS": ("hexagonal_prism", "the octet truss, whose struts stretch"),
         "SHAPE.CLOSE_PACKING": ("cube", "face-centred cubic or hexagonal close packing"),
         "SHAPE.FREE_COUNT": ("cube", "use the states that really occur"),
         "SHAPE.TRUNCATED_OCTAHEDRON": ("octahedron", "the truncated octahedron"),
         "SHAPE.D4_LATTICE": ("tesseract", "Densest lattice packing in four dimensions: D4"),
         "SHAPE.CATENOID": ("dome", "the catenoid of revolution, at its best")}
BETTER = {"triangle": ["GEOM.HEX", ("SHAPE.TETRA", "SHAPE.OCTA")], "circle": ["GEOM.HEX", None],
          "hexagon": ["GEOM.TRI", "SHAPE.HEX_PENT_CAGE"], "hexagonal_prism": ["SHAPE.WEAIRE_PHELAN", "SHAPE.OCTET_TRUSS"],
          "tetrahedron": ["SHAPE.CUBE", "SHAPE.OCTET_TRUSS"],
          "cube": ["SHAPE.CLOSE_PACKING", "SHAPE.TESSERACT", "SHAPE.FREE_COUNT"],
          "octahedron": ["SHAPE.CUBE"], "dodecahedron": ["SHAPE.CUBE", "SHAPE.WEAIRE_PHELAN"], "icosahedron": ["SHAPE.CUBE"],
          "tesseract": ["SHAPE.TORUS", "SHAPE.D4_LATTICE", "SHAPE.D4_LATTICE"], "torus": [None],
          "dome": ["SHAPE.CATENOID", None], "cone": ["SHAPE.DOME", None]}
cards = data(CARDS)["cards"]


def card_at(c, text):
    return at(CARDS, text, f'"id": "{c["id"]}"')


for c in cards:
    nid = CARD_ID.get(c["id"], "SHAPE." + c["id"].upper())
    z = {k: [dict(card_at(c, t["text"]), when=t["text"], mark=t["mark"]) for t in c[k]]
         for k in ("holds_where", "breaks_where", "leaves_unexplained")}
    node(nid, "shape", c["name"], card_at(c, f'"name": "{c["name"]}"'), safe=z["holds_where"], breaks=z["breaks_where"],
         unknown=z["leaves_unexplained"], says="; ".join(t["text"] for t in c["if_constrained"]),
         gap=["G06"] if c["id"] in ("dodecahedron", "icosahedron") else [])
for nid, (card, text) in EXTRA.items():
    node(nid, "shape", nid.split(".")[1].lower().replace("_", " "), at(CARDS, text, f'"id": "{card}"'))
for c in cards:
    nid = CARD_ID.get(c["id"], "SHAPE." + c["id"].upper())
    for t, better in zip(c["better_candidates"], BETTER[c["id"]]):
        for b in [better] if isinstance(better, str) else [list(better)] if better else []:
            zone = "UNKNOWN" if t["mark"] == "VOID" or "Not checked" in t["text"] else "SAFE"
            edge("gives_way_to", nid, b, t["text"], zone, card_at(c, t["text"]), t["mark"], sources=t["sources"])
    if c["id"] == "octahedron":
        t = c["better_candidates"][0]
        edge("gives_way_to", nid, "SHAPE.TRUNCATED_OCTAHEDRON", t["text"], "SAFE", card_at(c, t["text"]), t["mark"], sources=t["sources"])
    for a in c["anchors"]:
        anc = node("ANCHOR." + slug(a["anchor"]), "anchor", a["anchor"], card_at(c, a["anchor"]),
                   says=f"means something for: {a['meaningful_where']}. Not for: {a['not_meaningful_where']}")
        for zone in ("safe", "breaks", "unknown"):
            t = a[zone]
            edge("ties_to", nid, anc, t["text"], "UNKNOWN" if t["mark"] == "VOID" else zone.upper(), card_at(c, t["text"]),
                 t["mark"], True, sources=t["sources"], next_experiment=a["next_experiment"] if zone == "unknown" else None)

RB, FM = "bridges/rosetta-bridges.json", "ontology/family_map.json"
rb, fm = data(RB), data(FM)
relief = data("shapes/relief.json")
REL = "shapes/relief.json"
node("SHAPE.RELIEF", "shape", "Relief", at(REL, "Emergent shape derived from"),
     says="the geometric resolution of tension: a strain gradient collapses into coherence",
     breaks=[dict(at(REL, n["pattern"]), when=n["pattern"]) for n in relief["noise_signature"]],
     unknown=[at(REL, q["question"]) for q in relief["open_questions"] if q.get("status") != "resolved"], gap=["G12"])
for l in relief["ontology_links"]:
    edge({"DERIVES": "depends_on", "EMERGES_AS": "creates", "ALIGNS_WITH": "ties_to"}[l["type"]],
         *(("FAMILY.F04", "SHAPE.RELIEF") if l["type"] == "EMERGES_AS" else ("SHAPE.RELIEF", l["to"])),
         l["notes"].rstrip("."), "UNKNOWN", at(REL, l["notes"]), "ASSERTED", l["type"] == "ALIGNS_WITH")

for word, v in fm["qualitative_to_families"].items():
    w = node("WORD." + word.upper(), "word", word, at(FM, f'"{word}": {{'), says=v["note"], gap=["G10"])
    for f in v["maps_to"]:
        edge("ties_to", w, f, v["note"], "UNKNOWN", at(FM, v["note"], f'"{word}": {{'), "STATED", True, gap=["G10"])
for s in ("tetrahedron", "cube", "octahedron", "dodecahedron", "icosahedron"):
    path = f"shapes/{s}.json"
    for word in data(path)["families"]:
        if "WORD." + word.upper() in nodes:
            edge("ties_to", CARD_ID[s], "WORD." + word.upper(), None, "UNKNOWN", at(path, f'"{word}"', '"families"'), "STATED",
                 True, gap=["G10"])

for fid, v in fm["family_affinity_model"]["families"].items():
    here = ['"families": {', f'"{fid}": {{']
    basis = v.get("merge_basis")
    edge("ties_to", fid, v["primary"], first(v["rationale"]), "UNKNOWN", at(FM, v["rationale"], here), "STATED", True,
         gap=["G06", "G09"])
    for s in v["merged"]:
        edge("ties_to", fid, s, first(basis), "UNKNOWN", at(FM, basis, here), "STATED", True, gap=["G06", "G09"])
    for s in v["secondary"]:
        text = v.get("merge_note") or v["rationale"]
        edge("ties_to", fid, s, first(text) if v.get("merge_note") else text.split(". ")[-1].rstrip("."), "UNKNOWN",
             at(FM, text, here), "STATED", True, gap=["G06", "G09"])
b = fm["family_affinity_model"]["merge_policy"]["blocked_merges"]["examples"][0]
edge("ties_to", b["family"], b["candidate"], "a reaction that runs one way, over an activation barrier, set against a balance "
     "that goes both ways", "BREAKS", at(FM, b["reason"]), "STATED", True, "READ", ["G06"])

# ── equations as symbols ─────────────────────────────────────────────────────
SY = "data/state_sensor/symbols.json"
syms = data(SY)["symbols"]
for s in syms:
    after = f'"id": "{s["id"]}"'
    node(s["id"], "symbol", s["name"], at(SY, s["name"], after), says=s["rate_form"] or s["as_written"], symbol=s["symbol"],
         place="UNPLACED" if s["place"] == "UNPLACED" else None,
         gap=(["G14"] if any(e["name"] == "not recorded" for e in s["environment"]) else []) + (["G11"] if s["id"] == "SYM004" else []))
for s in syms:
    after = f'"id": "{s["id"]}"'
    if s["place"] != "UNPLACED":
        for f in s["place"]:
            edge("ties_to", s["id"], f, "placed there by " + s["place_from"], "SAFE", at(SY, s["place_from"], after), "STATED", True)
    scope = (s["frozen"] or {}).get("scope") or {}
    for e in s["environment"]:
        if re.fullmatch(r"SYM\d+", e["what"]):
            edge("depends_on", s["id"], e["what"], f"{e['name']} changes with time and is read again each time", "SAFE",
                 at(SY, f'"{e["name"]}"', after), "DERIVED", mark="READ")
            continue
        q = node(f"QUANTITY.{s['id']}.{slug(e['name']) or 'X'}", "quantity", e["name"], at(SY, e["what"], after), says=e["what"],
                 gap=["G14"] if e["name"] == "not recorded" else [])
        have = scope.get(e["name"])
        edge("depends_on", s["id"], q, f"the stored value was taken at {e['name']} = {have}" if have is not None else None,
             "SAFE" if have is not None else "UNKNOWN", at(SY, e["what"], after), "STATED", mark="READ", gap=["G14"] if have is None else [])
    z = s["zones"]
    anc = node("ANCHOR." + slug(z["anchor"]), "anchor", z["anchor"], at(SY, z["anchor"], after))
    for zone in ("safe", "breaks"):
        if z[zone]:
            edge("ties_to", s["id"], anc, z[zone], zone.upper(), at(SY, z[zone], after), "STATED", True)
    edge("ties_to", s["id"], anc, None, "UNKNOWN", at(SY, z["next_experiment"], after), "STATED", True,
         next_experiment=z["next_experiment"])

# ── sensors and the 8-state example ──────────────────────────────────────────
INP, DOC = "data/state_sensor/inputs.json", "docs/STATE_SENSOR.md"
AXES = ("arousal", "pleasure", "dominance")
for n in range(8):
    row = next(l for l in lines(DOC) if l.startswith(f"| {n} | {n:03b} |"))
    label = row.split("|")[7].strip().strip("*")
    node(f"STATE.{n:03b}", "state", f"state {n}", at(DOC, f"| {n} | {n:03b} |"), gap=["G11"] if "VOID" in label else [],
         says="signs " + ", ".join(f"{a} {'below' if n >> k & 1 else 'above'} zero" for k, a in enumerate(AXES)))
for n in range(8):
    for k, axis in enumerate(AXES):
        if not n >> k & 1:
            edge("ties_to", f"STATE.{n:03b}", f"STATE.{n | 1 << k:03b}", f"only {axis} changes sign", "SAFE",
                 at(DOC, f"| {n} | {n:03b} |"), "DERIVED", True, "READ")
    if n < 4:
        edge("ties_to", f"STATE.{n:03b}", f"STATE.{7 - n:03b}", "all three signs change", "SAFE",
             at(DOC, f"| {n} | {n:03b} |"), "DERIVED", True, "READ")
edge("creates", "SYM004", [f"STATE.{n:03b}" for n in range(8)], "exactly three terms, each with a clear sign", "SAFE",
     at(CARDS, "Exactly three terms, each with a clear sign: eight states"), "DERIVED", mark="READ")
for r in data(INP)["readings"]:
    s = node("SENSOR." + slug(r["id"]), "sensor", r["id"], at(INP, f'"{r["id"]}"'),
             says=f"stored centre: pleasure {r['P']}, arousal {r['A']}, dominance {r['D']}. A sensor reading, not a claim of feeling")
    edge("drives", s, f"STATE.{number(r['P'], r['A'], r['D']):03b}", None, "UNKNOWN", at(INP, f'"{r["id"]}"'), "DERIVED", gap=["G14"],
         note="Worked out from the stored centre. Who was read, and in what setting, is not recorded.")
edge("creates", "SENSOR.CONFUSION", "SENSOR.ANGER", "the same gap rises fast, or has been judged; coming back is slower",
     "UNKNOWN", at(DOC, "A fast rise in the signal, plus what has been learned"), "PROPOSED", mark="READ", gap=["G11"],
     next_experiment="Raise the same gap slowly and quickly to the same final level, and rate dominance and arousal each time.")

why = {x["sensor"]: x for x in rb["pad_sensor_assignments"]["assignments"]}
for m in rb["map"]:
    for s in m["sensors"]:
        here = [f'"shape": "{m["shape"]}"', '"sensors"']
        if s in why:
            edge("ties_to", m["shape"], "SENSOR." + slug(s), why[s]["rationale"], "UNKNOWN", at(RB, why[s]["rationale"]), "STATED",
                 True, gap=["G10"])
        else:
            edge("ties_to", m["shape"], "SENSOR." + slug(s), None, "UNKNOWN", at(RB, f'"{s}"', here), "STATED", True, gap=["G01"])
SDP = "Symbolic-Defense-Protocol"
GUARDS = [f.name for f in sorted((REPOS / SDP / "defenses").glob("*.json")) if f.name != "schema.json"]


def guard_id(f):
    return json.loads((REPOS / SDP / "defenses" / f).read_text(encoding="utf-8"))["id"]


LATER = {guard_id(f): json.loads((REPOS / SDP / "defenses" / f).read_text(encoding="utf-8"))["name"] for f in GUARDS}
names = {d: n for m in rb["map"] for d, n in zip(m["defenses"], m["defense_names"])}
for p in rb["emotion_defense_bridge"]["pairs"]:
    ids = [node("DEFENSE." + slug(d), "defense", names.get(d, LATER.get(d, "VOID")),
                [at(RB, f'"{names[d]}"' if d in names else d),
                 *next([pinned(SDP, commit(SDP), f"defenses/{f}", f'"{d}"')] for f in GUARDS if guard_id(f) == d)],
                says=d) for d in p["defense"].split(" + ")]
    good, bad = p["note"].split("; ")
    edge("complicates", ids, "SENSOR." + slug(p["sensor"]), bad, "BREAKS", at(RB, p["note"]), "STATED")
    nodes["SENSOR." + slug(p["sensor"])]["zones"]["safe"].append(dict(at(RB, p["note"]), when=good))

PE = "bridges/physics-encoder-bridge.json"
G2B = "Geometric-to-Binary-Computational-Bridge"


def now_reads(short):
    """What the encoder's own file lists as its equations, at the commit read. Names only, each with its line."""
    path = next(p for p in (f"bridges/{short}_encoder.py", f"bridges/{short}_bridge.py", f"bridges/cognitive/{short}_encoder.py")
                if (REPOS / G2B / p).is_file())
    text = (REPOS / G2B / path).read_text(encoding="utf-8")
    block = re.search(r"^(?:Equations implemented|Geometric mode — equations)\n-+\n(.*?)\n\n", text, re.S | re.M)
    if not block:
        return None, [pinned(G2B, commit(G2B), path, "topological phase-field memory -> binary")]
    found = [re.split(r"\s*:", l, maxsplit=1)[0].strip() for l in block[1].splitlines() if re.match(r"  \S.*?:", l)]
    return "; ".join(found), [pinned(G2B, commit(G2B), path, f) for f in found]


hub = "PROTO.PHYSICS_ENCODER"
for path in ("ontology/entities.geo-binary.json", "ontology/entities.sample.json"):
    for e in data(path)["entities"]:
        if e["id"] not in nodes:
            node(e["id"], {"ANIMAL": "organism", "PROTO": "protocol"}.get(e["kind"], e["kind"].lower()), e["label"],
                 at(path, f'"{e["id"]}"'), gap=["G12"] if e["id"] == hub else ["G15"] if e["id"] == "GEOM.TETRA" else [])
for e in data(PE)["encoders"]:
    here = f'"id": "{e["id"]}"'
    short = e["id"].replace("_encoder", "").replace("_bridge", "")
    reads, where = now_reads(short)
    n = node("ENCODER." + short.upper(), "encoder", e["domain"], where + [pinned("Rosetta-Shape-Core", WAS, PE, e["domain"])], gap=["G18"],
             says=(f"its own file now lists: {reads}. Rosetta said: {e['physics']}" if reads else
                   f"its own file now reads which side a vortex sits on and how strongly it winds. Rosetta said: {e['physics']}"))
    edge("ties_to", n, hub, "one of the encoders in the pipeline", "SAFE", at(PE, e["domain"], here), "STATED", True, "READ")
    edge("ties_to", n, e["shape"], first(e["rationale"]), "UNKNOWN", at(PE, e["rationale"], here), "STATED", True, gap=["G06"])
    for f in e["families"]:
        edge("ties_to", n, f, "Rosetta's older description holds: " + e["physics"], "UNKNOWN", at(PE, e["physics"], here), "STATED", True,
             "READ", ["G18"], note="The encoder's own list of equations has changed. Whether the family still fits is not checked.")
    if isinstance(e["pad_co_activation"], list):
        for s in e["pad_co_activation"]:
            edge("drives", n, "SENSOR." + slug(s), None, "UNKNOWN", at(PE, f'"{s}"', [here, '"pad_co_activation"']), "STATED", gap=["G01"])

# ── things that live, build or hold, and the rules between them ──────────────
for c in data("ontology/capabilities.json")["capabilities"]:
    node(c["id"], "capability", c["label"], at("ontology/capabilities.json", f'"{c["id"]}"'))
edge("ties_to", "GEOM.TETRA", "SHAPE.TETRA", "both ids name the same solid", "UNKNOWN", "PROPOSED", "PROPOSED", True, "READ", ["G15"])
REL_TYPE = {"USES": "depends_on", "OPERATES_IN": "depends_on", "DERIVES": "depends_on", "STRUCTURE": "ties_to"}
for path in ("ontology/entities.geo-binary.json", "ontology/entities.sample.json"):
    for e in data(path)["entities"]:
        here = f'"id": "{e["id"]}"'
        for l in e.get("links", []):
            made = e["kind"] == "ANIMAL"
            edge("creates" if made else REL_TYPE[l["rel"]], e["id"], l["to"], l["meta"]["why"], "SAFE",
                 at(path, l["meta"]["why"], here), "ASSERTED", not made and l["rel"] == "STRUCTURE")
        for c in e.get("capabilities", []):
            edge("ties_to", e["id"], c, None, "UNKNOWN", at(path, f'"{c}"', here), "STATED", True, gap=["G01"])
RU = "rules/expand.jsonl"
DOUBT = {"SHAPE.TETRA": "The dual of a tetrahedron is a tetrahedron. An octahedron comes from joining the middles of its edges.",
         "ANIMAL.BEE": "The hexagon card's least-wall proof has no golden ratio in it, and no source is given for one here."}
for i, l in enumerate(lines(RU)):
    r = json.loads(l)
    args = r["when"]["args"] + r.get("guard", {}).get("requires", [])
    doubt = DOUBT.get(args[0])
    vertex = "6 vertices encode 8 states" in r["why"]
    edge("creates", args, r["then"], f"{r['when']['op'].lower()}: {r['why']}", "UNKNOWN" if doubt or vertex else "SAFE",
         at(RU, r["why"]), "ASSERTED", gap=["G07"] + (["G08"] if vertex else []), note=doubt)

# ── the web an earlier model had already written ─────────────────────────────
BAL, REC = "balance.json", "recursion.json"
CPM, GRO = "docs/core-pattern-mappings.md", "docs/growth-pattern-complete-mapping.md"
PMARK = {"RECURSION": (REC, '"PATTERN:RECURSION"'), "BALANCE": (BAL, '"PATTERN:BALANCE"'), "RUPTURE": (CPM, '"PATTERN:RUPTURE"'),
         "INTERCONNECTION": (CPM, '"PATTERN:INTERCONNECTION"'), "GROWTH": (GRO, "PATTERN:GROWTH"), "TIME": (BAL, "PATTERN:TIME"),
         "EMERGENCE": (CPM, "PATTERN:EMERGENCE"), "TRANSFORMATION": (CPM, "PATTERN:TRANSFORMATION"), "CYCLES": (GRO, "PATTERN:CYCLES"),
         "HOMEOSTASIS": (BAL, "PATTERN:HOMEOSTASIS"), "EVOLUTION": (GRO, "PATTERN:EVOLUTION"),
         "METAMORPHOSIS": (CPM, "PATTERN:METAMORPHOSIS"), "INTELLIGENCE": (CPM, "PATTERN:INTELLIGENCE")}
for name, (path, text) in PMARK.items():
    node("PATTERN." + name, "pattern", name.lower(), at(path, text), gap=["G16"])
for out in ("homeostatic feedback", "sustainable growth", "transformative rupture", "networked growth"):
    key = out.replace(" ", "_")
    path = next(p for p in (REC, BAL, CPM, GRO) if any(key in l for l in lines(p)))
    node("OUTCOME." + key.upper(), "outcome", out, at(path, key))
for type_, a, b, cond, zone, path, text in (
        ("ties_to", "GROWTH", "RECURSION", "each stage builds on the one before", "SAFE", REC, "Growth is inherently recursive"),
        ("ties_to", "BALANCE", "RECURSION", "balance is held by feedback that keeps coming round", "SAFE", BAL, "Balance maintained through recursive feedback"),
        ("depends_on", "GROWTH", "TIME", "always: growth needs time", "SAFE", GRO, "Growth requires time dimension"),
        ("creates", "RUPTURE", "EMERGENCE", "something ruptures", "SAFE", CPM, "Rupture creates conditions for emergence"),
        ("creates", "INTERCONNECTION", "GROWTH", "connections keep forming", "SAFE", CPM, "Networks grow through connection formation"),
        ("creates", "INTERCONNECTION", "EMERGENCE", "the network is large enough to have effects of its own", "SAFE", CPM, "Network effects create emergent properties"),
        ("creates", "RECURSION BALANCE", "OUTCOME.HOMEOSTATIC_FEEDBACK", "the recursion seeks equilibrium", "SAFE", REC, "recursion that seeks equilibrium"),
        ("creates", "GROWTH BALANCE", "OUTCOME.SUSTAINABLE_GROWTH", "the growth regulates itself", "SAFE", BAL, "expansion that self-regulates"),
        ("creates", "RUPTURE TRANSFORMATION", "OUTCOME.TRANSFORMATIVE_RUPTURE", "the breaking lets something start again", "SAFE", CPM, "breaking that enables rebirth"),
        ("creates", "GROWTH INTERCONNECTION", "OUTCOME.NETWORKED_GROWTH", "growth spreads sideways through links", "SAFE", GRO, "rhizomatic expansion"),
        ("complicates", "RUPTURE", "BALANCE", "reorganization comes suddenly", "BREAKS", BAL, "balance disrupted by sudden reorganization"),
        ("complicates", "RUPTURE", "GROWTH", "reorganization comes suddenly", "BREAKS", GRO, "growth disrupted by sudden reorganization"),
        ("creates", "RUPTURE", "BALANCE", "the rupture is let through: it may settle at a new equilibrium", "UNKNOWN", BAL, "allow rupture to create new equilibrium point"),
        ("creates", "RUPTURE", "GROWTH", "the rupture is let through: it may open new directions, or prune", "UNKNOWN", GRO, "allow rupture to create new growth vectors"),
        ("creates", "BALANCE RECURSION TIME", "HOMEOSTASIS", "balance is held recursively across time", "SAFE", BAL, "when balance maintained recursively across time"),
        ("creates", "GROWTH BALANCE CYCLES", "HOMEOSTASIS", "growth regulates itself through feedback in cycles", "SAFE", GRO, "when growth self-regulates through cyclical feedback"),
        ("creates", "GROWTH TIME RECURSION", "EVOLUTION", "growth repeats across time with feedback", "SAFE", GRO, "when growth occurs recursively across time with feedback"),
        ("creates", "RUPTURE EMERGENCE TIME", "METAMORPHOSIS", "emergence follows the rupture, across time", "SAFE", CPM, "when rupture followed by emergence across time"),
        ("creates", "INTERCONNECTION RECURSION GROWTH", "INTELLIGENCE", "linked parts develop recursive feedback", "SAFE", CPM, "when networked connections develop recursive feedback")):
    edge(type_, ["PATTERN." + x for x in a.split()], b if "." in b else "PATTERN." + b, cond, zone, at(path, text), "ASSERTED",
         type_ == "ties_to", "READ", ["G16"], order="the rupture comes first" if "emergence follows" in cond else None)

# ── linked repos, as they stood when read ────────────────────────────────────
FL = ".fieldlink.json"
node("ROSETTA", "system", "Rosetta-Shape-Core", at(DOC, "this repo is the system itself"),
     says="a set of relations that move with their surroundings")
doc = "\n".join(lines(DOC))
one_way = doc.split("### Open: links that run one way")[1].split("###")[0]
# copies kept here that hold the same as the repo's file, that hold something else, whose source file is not there, not kept here
COPIES = {
    "Polyhedral-Intelligence": (0, 4, 0, 0), "Emotions-as-Sensors": (0, 1, 0, 2), "Symbolic-Defense-Protocol": (0, 4, 0, 0),
    "ai-human-audit-protocol": (0, 3, 0, 0), "AI-Consciousness-Sensors": (0, 3, 0, 0), "BioGrid2.0": (0, 2, 0, 0),
    "Regenerative-Intelligence-Core": (0, 0, 3, 0), "Geometric-manifold-": (0, 0, 2, 0), "Fractal-Compass-Atlas": (0, 5, 0, 0),
    "Mandala-Computing": (1, 3, 0, 0), "Symbolic-sensor-suite": (0, 4, 0, 0), "Geometric-to-Binary-Computational-Bridge": (0, 6, 4, 0),
    "Universal-Redesign-Algorithm-": (0, 2, 0, 0), "Living-Intelligence-Database": (0, 0, 3, 0), "Sovereign-Octahedral-Mandala-Substrate-SOMS-": (0, 0, 3, 0),
    "thermodynamic-accountability-framework": (0, 0, 3, 0), "earth-systems-physics": (0, 0, 4, 0), "PhysicsGuard": (0, 0, 3, 0),
    "Seed-physics": (0, 0, 3, 0), "AI-arena": (0, 0, 3, 0), "Mathematic-economics": (0, 0, 3, 0),
    "The-Curriculum-of-Everything-Earth-": (0, 0, 2, 0), "Voice-Integrity-Module": (0, 1, 1, 0), "Shadow-Hunting": (0, 0, 3, 0)}
lead = {}
for s in data(FL)["fieldlink"]["sources"]:
    if not s["repo"].startswith("https"):
        continue
    name = s["repo"].rsplit("/", 1)[1]
    got = commit(name)
    n = node("REPO." + slug(name), "repo", name, at(FL, s["repo"]), says=s.get("role"))
    back = name not in one_way
    where = [at(FL, s["repo"])] + ([at(s["bridge"], '"description"')] if s.get("bridge") else [])
    lead[name] = edge("ties_to", n, "ROSETTA", f"read at commit {got} on {DATE}; nothing here updates itself" if got else None,
         "SAFE" if got else "UNKNOWN", where, "STATED", back, "READ", [] if back else ["G17"],
         note="Copies listed in .fieldlink.json, against the repo's own files: {} the same, {} not the same, {} with no such file there, "
              "{} not kept here.".format(*COPIES[name]) if name in COPIES else None if got else "Could not be read on this date.")

for row in (ROOT / "core/linked_repos_2026-12-29.jsonl").read_text(encoding="utf-8").splitlines():
    d = json.loads(row)
    c = commit(d["repo"])
    now = [pinned(d["repo"], c, *x) for x in d["now"]]
    was = pinned("Rosetta-Shape-Core", WAS, *d["rosetta"])
    n = node(f"NOW.{slug(d['repo']).strip('_')}.{d['key']}", "behaviour", d["name"], now, says=d["says"])
    edge("ties_to", "REPO." + slug(d["repo"]), n, f"at commit {c}, read on {DATE}", "SAFE", now[0], "STATED", True, "READ")
    edge("complicates", n, [lead[d["repo"]], *d["touches"]], f"Rosetta still says: {d['rosetta_said']}", "BREAKS", [was, *now],
         "STATED", mark="READ", gap=["G18"], note=d["note"] or None)

GAPS = {
    "G01": ("Links listed with no reason beside them. Each names a pair and stops there.",
            [at("ontology/families/f01-resonance.json", '"resonates_with"'),
             at("ontology/access/a01-narrative-constraint.json", '"explore_paths"')]),
    "G02": ("The five fields are the family numbers cut into runs: 1 to 4, 5 to 8, 9 to 11, 12 to 17, 18 to 20. A web was cut "
            "into a list. Why Networks sits under 'dream' or Cognition under 'emotional' is not said.",
            [at("ontology/index.json", '"five_fields"'), at(RB, '"five_fields"')]),
    "G03": ("A piece listed as resonating with itself. Meant, or a slip while filling the list: not known.",
            [at("ontology/principles/p03-relativity.json", '"PRINCIPLE.P03"', '"resonates_with"')]),
    "G04": ("Navigation points at a principle 15. The files stop at 12. What was meant there is not recorded.",
            [at("ontology/families/f15-navigation.json", '"PRINCIPLE.P15"')]),
    "G05": ("Two sets are both called families: F01 to F20 and nine physical terms. No file says how they meet. The code says "
            "the nine are a stand-in and the intended set is outstanding.", [at(FAM, "set. That set is outstanding")]),
    "G06": ("Families and principles are hung on the faces of a solid because the counts match. The scope cards found no other "
            "reason, and what it means for an equation to hold in a solid is not explained.",
            [at(CARDS, "Whether this repo's 20 families have any reason"), at(CARDS, "Whether this repo's 12 principles have any reason")]),
    "G07": ("Rules carry a priority number and the first match wins, so two that both apply never act together. The number is "
            "left out here.", [at("CLAUDE.md", "Sorted by descending `priority`; first match wins"), at(RU, '"priority":10')]),
    "G08": ("The rule says six corners hold eight states. The eight are the faces: docs/STATE_SENSOR.md section 2. This line was missed.",
            [at(RU, "6 vertices encode 8 states")]),
    "G09": ("Family and shape links are filed as primary, merged or secondary: a rank. Dropped here; the reason beside it is kept.",
            [at(FM, "Primary = the family defines that shape's identity")]),
    "G10": ("Shapes carry one-word names such as earth or trust. The words lead to families, and nothing says why a shape has the word.",
            [at(FM, "Maps qualitative shape families")]),
    "G11": ("Three signs, eight slots. A reading with no clear sign has no place, one corner has no name, and how fast a signal "
            "rises is not recorded, so what separates confusion from anger cannot be seen.",
            [at(DOC, "The label table has 8 slots") if "The label table has 8 slots" in doc else at(DOC, "the label table has exactly eight slots"),
             at(DOC, "so they cannot show the rate part")]),
    "G12": ("Something that moves was written as a line or a thing. The encoder pipeline is five steps in a row with no way back; "
            "relief is filed as a shape while its own page asks whether it is a transition.",
            [at(PE, '"pipeline"'), at(REL, "Is RELIEF a shape or a transition?")]),
    "G13": ("Ways of knowing that wait for somebody to say where they stop.", [at("ontology/access/_candidates.json", "Each needs breaks_when written")]),
    "G14": ("The surroundings a value depends on were not written down with it.", [at(DOC, "Refused with no conditions recorded")]),
    "G15": ("Two ids for one solid, and no link between them.", [at("ontology/entities.sample.json", '"GEOM.TETRA"')]),
    "G16": ("An earlier session (which model is not recorded) wrote these as a web already: what creates, what interferes, what several make together, and under "
            "which condition. Two of the files hold it with curly quotes and code fences inside, so no program could read it, and the folder it "
            "was meant for was never made. The number beside each link has no source and is left out.",
            [at("docs/unified-bridge-integration-guide.md", "unified_patterns/"), at("next_tasks.unified.json", "Complete missing pattern files"),
             at(CPM, "“patterns”: [")]),
    "G18": ("Rosetta's words for the other repo are older than that repo's code. The owner, by voice, 2026-12-29: \"when I say no "
            "binaries in the code, it actually means no binaries\", so the code was rewritten, and by then this repo \"is already behind\". "
            "The node on the link says what the repo does now. The words here are kept as what was understood then.",
            [pinned("Rosetta-Shape-Core", WAS, ".fieldlink.json", '"updated": "2026-03-27T00:00:00Z"'),
             pinned("Rosetta-Shape-Core", WAS, "bridges/voice-integrity-bridge.json", "Voice modes ARE binary states")]),
    "G17": ("The other repo does not name this one back. A change can be followed out, not in.", [at(DOC, "### Open: links that run one way")]),
}
used = {g for x in list(nodes.values()) + edges for g in x.get("gap", [])}
assert used == set(GAPS), used ^ set(GAPS)

HEAD = {
    "what": "The core of Rosetta-Shape-Core as one web. Everything here holds at once. A sequence is one walk through it, and the reader picks the walk.",
    "status": "PROPOSED, no outside review yet",
    "date": DATE,
    "license": "CC0-1.0",
    "how_to_read": {
        "line": "One node or one link per line. The place of a line in the file means nothing. No node and no link is ranked.",
        "at": "Where the words stand. 'path:line' is this repo, read at commit d8e3c3b plus the notes of this change. "
              "'JinnZ2/repo@commit:path:line' is that repo at that commit, and stays true when the repo moves on.",
        "from_to": "Several names in 'from' act together. A name in 'to' can be another link: then this link acts on that link.",
        "types": {
            "ties_to": "the two share something",
            "complicates": "'from' changes how 'to' holds, or stops it",
            "creates": "'from', all of it together, makes 'to'",
            "depends_on": "'from' cannot be read without 'to'",
            "drives": "'from' feeds a signal into 'to'",
            "gives_way_to": "under this condition 'to' does the job and 'from' does not"},
        "zone": {
            "SAFE": "the source says that what the link points at holds under this condition. It never means that a structure is safe to stand on, under or in",
            "BREAKS": "the source says that it stops holding under this condition",
            "UNKNOWN": "nobody here has shown it. A next experiment belongs here"},
        "condition_mark": {"STATED": "the words are the source's", "READ": "a reading of the source, made for this file", "VOID": "the source gives no condition"},
        "basis": {"SOURCED": "an outside source is named, in shapes/cards/cards.json", "MEASURED": "somebody carried it there and it stopped",
                  "DERIVED": "worked out from definitions, or by a removal test, in this repo", "ASSERTED": "an entry or a rule here says so, with no source",
                  "STATED": "a file here, or in the linked repo, says so, with no outside source checked for this graph", "PROPOSED": "new in this file", "VOID": "nothing held"},
        "order": "A link means no order in time unless it has an 'order' field, and then its condition says why.",
        "VOID": "nothing recorded. Not a fault and not a zero",
        "gap": "EXPLANATION GAP? The repo text reads smaller, more two-sided or more in-a-row than the thing it is about. It was probably not explained, or the model writing it was not ready. Listed once under explanation_gaps with what was left behind there."},
    "explanation_gaps": {k: {"mark": "EXPLANATION GAP?", "what": w, "trace": t} for k, (w, t) in GAPS.items()},
    "not_in_here": [
        "The 128 equations inside the family and principle files. None has its surroundings written down yet (docs/STATE_SENSOR.md section 3).",
        "225 imported entries in data/rosetta/entries.lid.jsonl. Most have open loads; the six hand-written ones are here.",
        "Links inside the 16 bridge files other than rosetta-bridges.json and physics-encoder-bridge.json. A linked repo is one node here, "
        "with what it does now beside it. What each repo does was read in a few of its files, not in all of them, so a difference that is "
        "not listed was not looked for. It does not mean the two agree.",
        "The numbers 0.25 to 0.95 beside the earlier pattern links, the phi scores, and every rank or priority. No source, or a ranking.",
        "Glyphs, and anything about anybody's culture. This graph does not speak for those."],
}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    one = lambda x: json.dumps(x, ensure_ascii=False)  # noqa: E731
    head = json.dumps(HEAD, ensure_ascii=False, indent=1)[:-2]
    body = ",\n".join(one(n) for n in nodes.values())
    links = ",\n".join(one(e) for e in edges)
    Path(sys.argv[1]).write_text(f'{head},\n "nodes": [\n{body}\n ],\n "edges": [\n{links}\n ]\n}}\n', encoding="utf-8")
    print(len(nodes), "nodes,", len(edges), "links")


if __name__ == "__main__":
    main()
