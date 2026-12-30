"""Equations as symbols: snapshots refuse to be read outside their conditions."""
import json

import pytest

from rosetta_shape_core import symbols as sy
from rosetta_shape_core._graph import ROOT

ALL = sy.load()


def _node_ids():
    return {json.loads(p.read_text(encoding="utf-8"))["id"]
            for sub in ("families", "principles") for p in (ROOT / "ontology" / sub).glob("[fp][0-9]*.json")}


def test_every_symbol_names_its_environment_and_its_place():
    ids = _node_ids()
    for s in ALL.values():
        assert s["environment"], s["id"]
        assert "rate_form" in s and "source" in s
        if s["place"] == sy.UNPLACED:
            assert s["place_from"] is None
        else:
            assert s["place"] and set(s["place"]) <= ids
            assert s["place_from"], f"{s['id']} is placed without saying who placed it"


def test_snapshot_reads_only_in_its_own_conditions():
    t2 = ALL["SYM008"]
    here = {"T": 300, "strain_pct": 1.2, "distance_A": 4.8, "si29_fraction": 0.001}
    assert sy.frozen(t2, here) == 166
    with pytest.raises(sy.ScopeMismatchError, match="T=77"):
        sy.frozen(t2, dict(here, T=77))
    with pytest.raises(sy.ScopeMismatchError, match="not given"):
        sy.frozen(t2)
    # Found by GPT, WO-ROSETTAFIX1: a condition nobody recorded used to pass unseen.
    for extra in ({"T_units": "degC"}, {"G_readout": 999}):
        with pytest.raises(sy.ScopeMismatchError, match="not recorded"):
            sy.frozen(t2, {**here, **extra})


def test_snapshot_with_no_recorded_conditions_is_refused():
    with pytest.raises(sy.ScopeMismatchError, match="VOID"):
        sy.frozen(ALL["SYM009"])


def test_relation_without_a_number_is_refused():
    with pytest.raises(sy.ScopeMismatchError, match="relation"):
        sy.frozen(ALL["SYM001"])


def test_unplaced_is_allowed_and_listed(capsys):
    assert "SYM005" in [s["id"] for s in sy.unplaced()]
    assert sy.main(["--unplaced"]) == 0
    assert "boundary-crossed signal" in capsys.readouterr().out
    assert sy.main([]) == 0


def test_every_symbol_has_an_anchor_and_leaves_the_unknown_open():
    for s in ALL.values():
        z = s["zones"]
        assert z["anchor"] and z["next_experiment"], s["id"]
        assert z["unknown"] is None, f"{s['id']}: the unknown zone holds an answer"
