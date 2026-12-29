"""The 8-state code: geometry, moves, and the gaps that must stay visible."""
import json

from rosetta_shape_core import state_sensor as ss
from rosetta_shape_core._sensors import PAD_STATES
from rosetta_shape_core.octa_triple import ENCODING_PATH, OctaTriple

ENC = json.loads(ENCODING_PATH.read_text(encoding="utf-8"))
RESTAGED = ("the staged encoding lost its 2026-12-29 corrections (restaged from upstream?); "
            "see docs/STATE_SENSOR.md")

# GEIS/octahedral_state.py in Geometric-to-Binary-Computational-Bridge, read at 230d2ca
GEIS = {0: (.25, .25, .25), 1: (.25, -.25, .25), 2: (-.25, .25, .25), 3: (-.25, -.25, .25),
        4: (.25, .25, -.25), 5: (.25, -.25, -.25), 6: (-.25, .25, -.25), 7: (-.25, -.25, -.25)}


def _one_bit(a, b):
    return bin(a ^ b).count("1") == 1


def test_stored_coordinates_are_the_cube_corners_of_the_named_source():
    for s in ENC["states"]:
        signs = tuple(1 if v > 0 else -1 for v in GEIS[s["state"]])
        assert tuple(s["cartesian"]) == signs, RESTAGED
        assert ss.corner(s["state"]) == signs


def test_every_listed_move_changes_one_bit_and_goes_both_ways():
    moves = {int(k): v for k, v in ENC["transitions"]["adjacency"].items()}
    assert sum(len(v) for v in moves.values()) == 24, RESTAGED
    octa = OctaTriple()
    for a, targets in moves.items():
        assert targets == ss.neighbours(a) == sorted(octa.adjacent(a))
        for b in targets:
            assert _one_bit(a, b)
            assert a in moves[b]


def test_gray_code_column_is_a_closed_one_bit_walk():
    codes = [int(s["gray_code"], 2) for s in ENC["states"]]
    assert sorted(codes) == list(range(8))
    assert all(_one_bit(codes[i], codes[(i + 1) % 8]) for i in range(8))


def test_old_values_are_kept():
    old = ENC["local_corrections"][0]["old_values"]
    assert old["states"][0]["cartesian"] == [1.0, 0.0, 0.0]
    assert old["transitions"]["adjacency"]["6"] == [0, 2, 4, 7]
    assert len(old["states"]) == 8


def test_number_and_corner_are_inverse_and_opposite_flips_all_signs():
    for n in range(8):
        c = ss.corner(n)
        assert ss.number(*c) == n
        assert ss.corner(ss.opposite(n)) == tuple(-v for v in c)


def test_zero_axis_is_void_not_a_guess():
    assert ss.number(0.0, 0.5, 0.5) is None


def test_label_table_corner_matches_its_own_signs():
    for s in PAD_STATES:
        if "~" in s["pad"]:
            assert s["corner"] is None
        else:
            assert ss.number(*(1 if part[1] == "+" else -1 for part in s["pad"].split())) == s["corner"]


def test_exactly_one_corner_has_no_label_and_anger_lands_there():
    empty = [n for n in range(8) if ss.named_state(n) is None]
    assert empty == [2]
    inputs = ss.load_inputs()
    assert sorted(k for k, v in inputs.items() if ss.number(*v) == 2) == ["anger", "betrayal"]


def test_missing_input_is_reported_not_filled():
    r = ss.read_mix(["anger", "no_such_reading"])
    assert r["void"] == ["no_such_reading"]
    assert r["state"] == 2
    assert ss.read_mix(["no_such_reading"])["state"] is None


def test_activation_weights_the_mix():
    assert ss.read_mix(["anger", "trust"], {"anger": 1.0, "trust": 0.1})["state"] == 2
    assert ss.read_mix(["anger", "trust"], {"anger": 0.1, "trust": 1.0})["state"] == 1


def test_bridge_records_all_read():
    rows = ss.read_bridges()
    assert len(rows) == 24
    assert not any(r["void"] for r in rows)
    # trust and dignity cancel exactly on arousal, so there is no sign to read
    assert [r["record"] for r in rows if r["state"] is None] == ["gravity_encoder"]


def test_cli(capsys):
    assert ss.main([]) == 0
    assert "VOID" in capsys.readouterr().out
    assert ss.main(["--bridges"]) == 0
    assert ss.main(["--read", "anger", "nope"]) == 0
    assert "no stored values: nope" in capsys.readouterr().out


def test_confusion_and_anger_are_one_step_apart_on_dominance():
    inputs = ss.load_inputs()
    confusion, anger = ss.number(*inputs["confusion"]), ss.number(*inputs["anger"])
    assert (confusion, anger) == (6, 2)
    assert confusion ^ anger == 4  # the dominance bit
