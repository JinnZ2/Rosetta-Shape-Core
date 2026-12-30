# SPDX-License-Identifier: CC0-1.0
"""Read and check the equations in the family and principle files.

Each equation is a relation that depends on its environment, not a fixed value. Beside the
original ``formula`` a filled equation carries:

    relation      the equation, where ``formula`` was words, incomplete or did not hold
    rate_form     how it moves in time. null means none is given; ``rate_note`` says why
    environment   every quantity it depends on: name, what it is, unit
    zones         safe: where it holds. breaks: where it fails
    units_check   terms that must share one unit. null means not checked; ``units_note`` says why
    correction    dated note, where ``formula`` or ``why`` does not hold as written

A passing units check does not show an equation is true. It cannot see a wrong sign, a wrong
pure number or a wrong claim about scope.

Usage:
    python -m rosetta_shape_core.equations                # check all, print counts
    python -m rosetta_shape_core.equations FAMILY.F05     # print one node
"""
from __future__ import annotations

import ast
import json
import sys
import unicodedata
from fractions import Fraction
from typing import Dict, Iterator, List, Optional, Tuple

from rosetta_shape_core._graph import ROOT

Dim = Dict[str, Fraction]

_DERIVED = {
    "N": "kg*m/s^2", "J": "kg*m^2/s^2", "W": "kg*m^2/s^3", "Pa": "kg/(m*s^2)", "Hz": "1/s",
    "C": "A*s", "V": "kg*m^2/(A*s^3)", "ohm": "kg*m^2/(A^2*s^3)", "T": "kg/(A*s^2)",
    "H": "kg*m^2/(A^2*s^2)", "F": "A^2*s^4/(kg*m^2)",
}
# eV: natural units, where every quantity is a power of energy. count, X, U: a population,
# a measured quantity and a control output whose own units are set by the case.
_BASE = {"kg", "m", "s", "A", "K", "mol", "eV", "count", "X", "U"}
_ONE = {"1", "rad", "bit", "nat"}


def _mul(a: Dim, b: Dim, sign: int = 1) -> Dim:
    out = dict(a)
    for k, v in b.items():
        out[k] = out.get(k, Fraction(0)) + sign * v
    return {k: v for k, v in out.items() if v}


def _number(node: ast.AST) -> Fraction:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_number(node.operand)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _number(node.left) / _number(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return Fraction(node.value)
    raise ValueError("an exponent must be a plain number")


def _dim(node: ast.AST, names: Dict[str, Dim]) -> Dim:
    if isinstance(node, ast.Constant):
        return {}
    if isinstance(node, ast.Name):
        if node.id not in names:
            raise ValueError(f"'{node.id}' has no unit in the environment")
        return names[node.id]
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Pow):
            power = _number(node.right)
            return {k: v * power for k, v in _dim(node.left, names).items() if v * power}
        if isinstance(node.op, (ast.Mult, ast.Div)):
            return _mul(_dim(node.left, names), _dim(node.right, names),
                        1 if isinstance(node.op, ast.Mult) else -1)
    raise ValueError("only products, quotients and powers are allowed")


def unit(text: str) -> Dim:
    """'kg*m/s^2' to powers of base units."""
    names: Dict[str, Dim] = {b: {b: Fraction(1)} for b in _BASE}
    names.update({o: {} for o in _ONE})
    for name, meaning in _DERIVED.items():
        names[name] = _dim(ast.parse(meaning.replace("^", "**"), mode="eval").body, names)
    return _dim(ast.parse(text.replace("^", "**"), mode="eval").body, names)


def key(name: str) -> str:
    """The form an environment name takes inside units_check: 'ω₀' is 'ω0'."""
    return "".join(c for c in unicodedata.normalize("NFKC", name) if c.isalnum() or c == "_")


def check_units(eq: dict) -> Optional[str]:
    """None when every term shares one unit, else what is wrong."""
    try:
        names = {key(e["name"]): unit(e["unit"]) for e in eq["environment"]}
        dims = [_dim(ast.parse(unicodedata.normalize("NFKC", t).strip(), mode="eval").body, names)
                for t in eq["units_check"].split("~")]
    except (ValueError, SyntaxError) as err:
        return str(err)
    if len(dims) < 2:
        return "nothing to compare"
    return None if all(d == dims[0] for d in dims) else f"units differ: {eq['units_check']}"


def files() -> List:
    onto = ROOT / "ontology"
    return sorted((onto / "families").glob("*.json")) + sorted((onto / "principles").glob("*.json"))


def equations(node: dict) -> List[dict]:
    fourth = [node["fourth_equation"]] if node.get("fourth_equation") else []
    return node.get("key_equations", []) + fourth + node.get("added_equations", [])


def load() -> Iterator[Tuple[dict, dict]]:
    for path in files():
        node = json.loads(path.read_text(encoding="utf-8"))
        for eq in equations(node):
            yield node, eq


def findings(eq: dict) -> List[str]:
    """What is missing from one equation, or does not balance."""
    out = []
    if not eq.get("environment") or not all(e.get("name") and e.get("what") and e.get("unit")
                                            for e in eq["environment"]):
        out.append("environment not named")
    zones = eq.get("zones", {})
    out += [f"zone '{z}' not stated" for z in ("safe", "breaks") if not zones.get(z)]
    if not eq.get("rate_form") and not eq.get("rate_note"):
        out.append("no rate form, and no reason given")
    if eq.get("units_check"):
        bad = check_units(eq)
        out += [bad] if bad else []
    elif not eq.get("units_note"):
        out.append("units not checked, and no reason given")
    return out


def format_equation(eq: dict, indent: str = "    ") -> List[str]:
    """Lines for one equation. Fields that are not there are left out."""
    lines = [f"{indent}{eq.get('name', '')}: {eq.get('formula') or eq.get('relation', '')}"]
    if eq.get("formula") and eq.get("relation"):
        lines.append(f"{indent}  relation: {eq['relation']}")
    if eq.get("rate_form") or eq.get("rate_note"):
        lines.append(f"{indent}  rate:     {eq.get('rate_form') or 'none: ' + eq['rate_note']}")
    if eq.get("environment"):
        lines.append(f"{indent}  depends on:")
        lines += [f"{indent}    {e['name']} [{e['unit']}] {e['what']}" for e in eq["environment"]]
    for zone, words in eq.get("zones", {}).items():
        lines.append(f"{indent}  {zone}: {words}")
    if eq.get("correction"):
        lines.append(f"{indent}  correction {eq['correction']['date']}: {eq['correction']['note']}")
    return lines


def main(argv: Optional[List[str]] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args:
        hits = [(n, e) for n, e in load() if n["id"] == args[0]]
        if not hits:
            print(f"no equations for {args[0]}")
            return 1
        print(f"{hits[0][0]['id']}  {hits[0][0]['name']}")
        for _, eq in hits:
            print("\n".join([""] + format_equation(eq)))
        return 0
    rows = [(n["id"], e, findings(e)) for n, e in load()]
    for nid, eq, bad in rows:
        for b in bad:
            print(f"  {nid} {eq.get('name')}: {b}")
    checked = sum(1 for _, e, _ in rows if e.get("units_check"))
    print(f"{len(rows)} equations; {sum(1 for _, e, _ in rows if e.get('rate_form'))} with a rate form; "
          f"{checked} with units checked; {sum(1 for _, e, _ in rows if e.get('correction'))} with a correction; "
          f"{sum(1 for *_, b in rows if b)} with findings")
    return 1 if any(b for *_, b in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
