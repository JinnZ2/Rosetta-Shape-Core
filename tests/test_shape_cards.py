# SPDX-License-Identifier: CC0-1.0
import copy

from rosetta_shape_core import shape_cards as sc
from rosetta_shape_core._graph import ROOT


def test_every_line_has_a_source_or_says_it_has_none():
    assert sc.problems(sc.load()) == []


def test_the_shapes_asked_for_are_there_and_the_count_is_not_fixed():
    ids = {c["id"] for c in sc.load()["cards"]}
    assert {"tetrahedron", "cube", "octahedron", "dodecahedron", "icosahedron", "triangle",
            "circle", "hexagon", "hexagonal_prism", "tesseract", "torus"} <= ids


def test_a_claim_without_a_source_is_caught():
    data = copy.deepcopy(sc.load())
    data["cards"][0]["holds_where"][0]["sources"] = []
    data["cards"][1]["breaks_where"] = []
    found = sc.problems(data)
    assert any("SOURCED with no source" in p for p in found) and any("empty" in p for p in found)


def test_every_source_is_used_and_solids_point_at_real_files():
    data = sc.load()
    used = {s for c in data["cards"] for _, line in sc.lines(c) for s in line["sources"]}
    assert used == set(data["sources"])
    files = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "shapes").glob("*.json"))
    assert all(f'"id": "{c["shape_file"]}"' in files for c in data["cards"] if c["shape_file"])


def test_cli_prints_one_card_with_sources(capsys):
    assert sc.main(["torus"]) == 0
    out = capsys.readouterr().out
    assert "ANCHOR" in out and "NEXT EXPERIMENT" in out and "BREAKS WHERE" in out and "SOURCES" in out and "CIRCLE" not in out


def test_unknown_is_a_starting_point_and_holds_no_answer():
    data = copy.deepcopy(sc.load())
    assert all(a["next_experiment"] for c in data["cards"] for a in c["anchors"])
    data["cards"][0]["anchors"][0]["unknown"] = {"text": "x", "mark": "DERIVED", "sources": []}
    data["cards"][1]["anchors"] = []
    found = sc.problems(data)
    assert any("holds an answer" in p for p in found) and any("no anchor" in p for p in found)


def test_shelter_surface_numbers():
    from math import pi, sqrt
    ratio = {"half sphere": 2 * pi / (2 * pi / 3) ** (2 / 3), "box": 3 / 0.5 ** (2 / 3)}
    cone = {k: pi * sqrt(1 + k * k) / (pi * k / 3) ** (2 / 3) for k in (1.2, sqrt(2), 1.6, 2)}
    assert round(ratio["half sphere"], 2) == 3.84 and round(ratio["box"], 2) == 4.76
    assert min(cone, key=cone.get) == sqrt(2) and round(cone[sqrt(2)], 2) == 4.19
    assert round(cone[sqrt(2)] / ratio["half sphere"], 2) == 1.09 and round(cone[2] / ratio["half sphere"], 2) == 1.12
