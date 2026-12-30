# SPDX-License-Identifier: CC0-1.0
from itertools import product

import pytest

from rosetta_shape_core import state_sensor as ss
from rosetta_shape_core.relation_shape import relation_shape, repo_relations, sign_states


@pytest.mark.parametrize("axes", [1, 2, 3, 4, 5])
def test_the_count_follows_the_axes(axes):
    full = {str(v): v for v in product((-1, 1), repeat=axes)}
    s = sign_states(full)
    assert len(s["points"]) == 2 ** axes
    assert len(s["links"]) == axes * 2 ** (axes - 1)


def test_three_full_axes_give_the_cube_and_four_do_not():
    assert sign_states({str(v): v for v in product((-1, 1), repeat=3)})["same_counts_as"] == "cube"
    assert sign_states({str(v): v for v in product((-1, 1), repeat=4)})["same_counts_as"] is None


def test_stored_readings_fill_six_states_and_agree_with_the_state_number():
    inputs = ss.load_inputs()
    s = sign_states(inputs)
    assert len(s["points"]) == 6 and not s["void"]
    assert {frozenset(v) for v in s["held"].values()} == {
        frozenset(r["inputs"]) for r in ss.table() if r["inputs"]}
    assert sorted(s["held"]["-++"]) == ["anger", "betrayal"]


def test_a_fourth_term_splits_a_state_instead_of_being_refused():
    # Made-up fourth value: +1 the other party knew the boundary, -1 they did not.
    p, a, d = ss.load_inputs()["anger"]
    s = sign_states({"boundary known": (p, a, d, 1), "boundary not known": (p, a, d, -1)})
    assert s["points"] == ["-+++", "-++-"] or s["points"] == ["-++-", "-+++"]
    assert len(s["links"]) == 1


def test_zero_is_void_and_mixed_axes_are_refused():
    assert sign_states({"x": (0, 1, 1)})["void"] == ["x"]
    with pytest.raises(ValueError):
        sign_states({"x": (1, 1), "y": (1, 1, 1)})


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_a_value_that_is_not_a_finite_number_has_no_sign(bad):
    assert ss.number(bad, 1, 1) is None and ss.number(1, 1, bad) is None
    assert ss.read_mix(["x"], inputs={"x": (0.5, bad, 0.5)})["state"] is None
    assert sign_states({"x": (bad, 1, 1), "y": (1, 1, 1)})["void"] == ["x"]


def test_the_shape_counts_names_not_quantities():
    base = relation_shape({"a": ["x", "y"], "b": ["x"]})
    again = relation_shape({"a": ["x", "x", "y", "a"], "b": ["x"]})
    alias = relation_shape({"a": ["x", "y"], "b": ["z"]})
    assert (base["points"], base["links"]) == (again["points"], again["links"])
    assert (len(alias["points"]), len(alias["links"]), alias["pieces"]) == (5, 3, 2)


def test_adding_a_relation_grows_the_shape():
    small = relation_shape({"A": ["t"]})
    grown = relation_shape({"A": ["t", "u"], "B": ["t", "u"]})
    assert (len(small["points"]), small["loops"]) == (2, 0)
    assert (len(grown["points"]), len(grown["links"]), grown["loops"]) == (4, 4, 1)


def test_repo_symbols_are_all_in_and_match_no_regular_solid():
    rel = repo_relations()
    s = relation_shape(rel)
    assert set(rel) <= set(s["points"])
    assert ("SYM001", "SYM003") in s["links"] and ("SYM003", "SYM004") in s["links"]
    assert s["same_counts_as"] is None
