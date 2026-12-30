# SPDX-License-Identifier: CC0-1.0
"""The core graph holds together, bad links are caught, and any walk can be taken."""
import copy
import json
import re

import pytest

from rosetta_shape_core import core_graph as cg

GRAPH = cg.load()


def tiny():
    where = [{"at": "a.md:1", "text": "wind"}]
    zones = {"safe": [], "breaks": [], "unknown": []}
    link = {"both_ways": False, "condition_mark": "STATED", "basis": "STATED", "provenance": where}
    return {
        "how_to_read": GRAPH["how_to_read"], "explanation_gaps": {"G01": {"mark": "EXPLANATION GAP?", "what": "x", "trace": []}},
        "nodes": [{"id": i, "kind": "k", "name": i.lower(), "says": "VOID", "zones": zones, "provenance": where} for i in "ABCDE"],
        "edges": [
            {"id": "L1", "type": "creates", "from": ["A", "B"], "to": ["C"], "condition": "wind and snow", "zone": "SAFE", **link},
            {"id": "L2", "type": "complicates", "from": ["D"], "to": ["L1"], "condition": "the snow is wet", "zone": "BREAKS", **link},
            {"id": "L3", "type": "ties_to", "from": ["C"], "to": ["E"], "condition": "VOID", "zone": "UNKNOWN", **link,
             "both_ways": True, "condition_mark": "VOID"}]}


@pytest.fixture
def root(tmp_path):
    (tmp_path / "a.md").write_text("wind\n", encoding="utf-8")
    return tmp_path


def ids(rings):
    return [sorted(e["id"] for e in ring) for ring in rings]


def test_the_core_is_whole():
    found = cg.check(GRAPH)
    assert found["errors"] == []
    assert len(GRAPH["nodes"]) > 300 and len(GRAPH["edges"]) > 700


def test_every_link_has_type_condition_zone_and_source():
    for e in GRAPH["edges"]:
        assert e["type"] in GRAPH["how_to_read"]["types"] and e["condition"] and e["zone"] in cg.ZONES and e["provenance"]


def test_the_three_kinds_the_owner_named_are_all_in_use():
    assert {"ties_to", "complicates", "creates"} <= {e["type"] for e in GRAPH["edges"]}


def test_several_act_together_and_links_act_on_links():
    c = cg.counts(GRAPH)
    assert c["several_together"] and c["acts_on_a_link"]


def test_an_order_in_time_is_always_explained():
    for e in GRAPH["edges"]:
        assert not e.get("order") or e["condition"] != cg.VOID


def test_one_link_or_node_per_line():
    rows = [r.strip().rstrip(",") for r in cg.PATH.read_text(encoding="utf-8").splitlines() if r.startswith('{"id"')]
    assert len(rows) == len(GRAPH["nodes"]) + len(GRAPH["edges"])
    assert all(json.loads(r)["id"] for r in rows)


def test_tiny_graph_is_clean(root):
    assert not any(cg.check(tiny(), root).values())


@pytest.mark.parametrize("spoil, says", [
    (lambda g: g["edges"][0].pop("type"), "type"),
    (lambda g: g["edges"][0].update(type="is_above"), "type"),
    (lambda g: g["edges"][0].update(condition=""), "no condition"),
    (lambda g: g["edges"][0].update(condition="VOID"), "VOID on one side"),
    (lambda g: g["edges"][2].update(zone="SAFE"), "SAFE without a condition"),
    (lambda g: g["edges"][2].update(order="C first"), "an order with no condition"),
    (lambda g: g["edges"][0].update(zone="MAYBE"), "zone"),
    (lambda g: g["edges"][0].update(basis="GUESS"), "basis"),
    (lambda g: g["edges"][0].pop("provenance"), "no provenance"),
    (lambda g: g["edges"][0].update(provenance=[{"at": "a.md", "text": "wind"}]), "without a line"),
    (lambda g: g["edges"][0].update(to=["Z"]), "dangling Z"),
    (lambda g: g["edges"][1].update(to=["L2"]), "dangling L2"),
    (lambda g: g["edges"][0].update(to=[]), "an end is empty"),
    (lambda g: g["edges"][0].update(priority=1), "ranks it"),
    (lambda g: g["nodes"][0].update(weight=0.9), "ranks it"),
    (lambda g: g["nodes"][0].update(gap=["G99"]), "no such gap"),
    (lambda g: g["nodes"].append(copy.deepcopy(g["nodes"][0])), "id used 2 times"),
])
def test_a_bad_link_is_caught(root, spoil, says):
    g = tiny()
    spoil(g)
    assert any(says in e for e in cg.check(g, root)["errors"])


def test_edited_pages_are_news_and_not_errors(root):
    (root / "a.md").write_text("new top line\nwind\n", encoding="utf-8")
    found = cg.check(tiny(), root)
    assert found["moved"] and not found["errors"] and not found["changed"]
    (root / "a.md").write_text("something else\n", encoding="utf-8")
    found = cg.check(tiny(), root)
    assert found["changed"] and not found["errors"]


def test_a_pinned_citation_says_when_it_was_not_opened(root):
    g = tiny()
    g["edges"][0]["provenance"] = [{"at": "JinnZ2/Else@abcdef0:b.md:3", "text": "wind"}]
    found = cg.check(g, root)
    assert found["unopened"] == ["L1: JinnZ2/Else@abcdef0:b.md:3"] and not found["errors"]
    assert cg.check(g, root, repos=root)["unopened"]


def test_a_walk_goes_out_in_rings():
    assert ids(cg.walk(tiny(), ["A"], 1)) == [["L1"]]
    assert ids(cg.walk(tiny(), ["A"], 2)) == [["L1"], ["L2", "L3"]]


def test_a_walk_by_type_zone_and_condition():
    g = tiny()
    assert ids(cg.walk(g, ["C"], 3, types=["creates"])) == [["L1"]]
    assert ids(cg.walk(g, ["C"], 3, zones=["UNKNOWN"])) == [["L3"]]
    assert ids(cg.walk(g, ["D"], 3, when="SNOW")) == [["L2"], ["L1"]]


def test_forwards_only():
    assert cg.walk(tiny(), ["C"], 1, types=["creates"], along=True) == []
    assert ids(cg.walk(tiny(), ["E"], 1, along=True)) == [["L3"]]


def test_the_place_in_the_file_changes_no_walk():
    a, b = tiny(), tiny()
    b["edges"].reverse()
    b["nodes"].reverse()
    assert ids(cg.walk(a, ["A"], 3)) == ids(cg.walk(b, ["A"], 3))


def test_ways_between_two_nodes():
    assert ids(cg.between(tiny(), "A", "E")) == [["L1"], ["L3"]]
    assert cg.between(tiny(), "A", "E", types=["creates"]) == []


def test_islands():
    g = tiny()
    assert cg.islands(g) == [["A", "B", "C", "D", "E"]]
    g["edges"].pop()
    assert cg.islands(g) == [["A", "B", "C", "D"], ["E"]]


def test_every_gap_has_a_trace_and_is_used():
    used = {g for x in GRAPH["nodes"] + GRAPH["edges"] for g in x.get("gap", [])}
    assert used == set(GRAPH["explanation_gaps"])
    assert all(v["mark"] == "EXPLANATION GAP?" and v["trace"] for v in GRAPH["explanation_gaps"].values())


def test_what_a_linked_repo_does_is_cited_from_that_repo_at_a_commit():
    now = [n for n in GRAPH["nodes"] if n["kind"] == "behaviour"]
    assert now
    for n in now:
        assert all(cg.PINNED.match(p["at"]) and "/Rosetta-Shape-Core@" not in p["at"] for p in n["provenance"])
        differs = [e for e in GRAPH["edges"] if e["from"] == [n["id"]] and e["type"] == "complicates"]
        assert len(differs) == 1 and differs[0]["zone"] == "BREAKS" and re.match(r"L\d+", differs[0]["to"][0])


@pytest.mark.parametrize("argv, code, words", [
    ([], 0, "nodes:"), (["--check"], 0, "0 errors"), (["--gaps"], 0, "EXPLANATION GAP?"), (["--islands"], 0, "hang together"),
    (["--find", "network"], 0, "FAMILY.F12"), (["FAMILY.F12", "--rings", "2", "--type", "creates"], 0, "ring 1"),
    (["FAMILY.F20", "--to", "GEOM.HEX"], 0, "ring 2"), (["FAMILY.F99"], 2, "not in the graph"),
    (["FAMILY.F01", "--type", "beats"], 2, "beats"), (["L0001"], 0, "when:")])
def test_command_line(capsys, argv, code, words):
    assert cg.main(argv) == code
    assert words in capsys.readouterr().out
