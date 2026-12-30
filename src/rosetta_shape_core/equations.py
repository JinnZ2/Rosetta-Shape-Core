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
    correction_addenda  later dated notes beside the original correction
    superseded    old field text kept beside a replacement, with its date

A passing units check does not show an equation is true. It cannot see a wrong sign, a wrong
pure number or a wrong claim about scope. The relation line is read only where a clause reduces
to plain arithmetic or a plain dimensional expression; all other relation clauses are reported
as not checked, and the formula and rate_form lines are not machine-checked at all.

Usage:
    python -m rosetta_shape_core.equations                # check all, print counts
    python -m rosetta_shape_core.equations FAMILY.F05     # print one node
"""
from __future__ import annotations

import ast
import json
import re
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
    """The form an environment name takes inside units_check: 'ω₀' is 'ω0', and g' is gp.

    Primes map to ``p`` so g and g' cannot collapse onto the same key.
    """
    out = []
    for c in unicodedata.normalize("NFKC", name):
        if c.isalnum() or c == "_":
            out.append(c)
        elif c in "'′":
            out.append("p")
    return "".join(out)


def check_units(eq: dict) -> Optional[str]:
    """None when every term shares one unit, else what is wrong."""
    try:
        names: Dict[str, Dim] = {}
        origin: Dict[str, str] = {}
        for e in eq["environment"]:
            k = key(e["name"])
            u = unit(e["unit"])
            if k in names and names[k] != u:
                raise ValueError(f"environment names share key '{k}' with different units: '{origin[k]}' and '{e['name']}'")
            origin[k] = e["name"]
            names[k] = u
        dims = [_dim(ast.parse(unicodedata.normalize("NFKC", t).strip(), mode="eval").body, names)
                for t in eq["units_check"].split("~")]
    except (ValueError, SyntaxError) as err:
        return str(err)
    if len(dims) < 2:
        return "nothing to compare"
    return None if all(d == dims[0] for d in dims) else f"units differ: {eq['units_check']}"


_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")
_DIMLESS_FUNCS = {"sin", "cos", "tan", "tanh", "exp", "ln", "log", "arcsin", "arccos", "arctan"}


def _numeric_value(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _numeric_value(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)):
        a, b = _numeric_value(node.left), _numeric_value(node.right)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if isinstance(node.op, ast.Div):
            return a / b
        return a ** b
    raise ValueError("not a plain number")


def _dim_rel(node: ast.AST, names: Dict[str, Dim]) -> Dim:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return {}
    if isinstance(node, ast.Name):
        if node.id in names:
            return names[node.id]
        k = key(node.id)
        if k in names:
            return names[k]
        raise ValueError(f"'{node.id}' has no unit in the environment")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return _dim_rel(node.operand, names)
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Pow):
            power = _number(node.right)
            return {k: v * power for k, v in _dim_rel(node.left, names).items() if v * power}
        if isinstance(node.op, (ast.Add, ast.Sub)):
            a, b = _dim_rel(node.left, names), _dim_rel(node.right, names)
            if a != b:
                raise ValueError("adds terms with different units")
            return a
        if isinstance(node.op, (ast.Mult, ast.Div)):
            return _mul(_dim_rel(node.left, names), _dim_rel(node.right, names),
                        1 if isinstance(node.op, ast.Mult) else -1)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        fn = node.func.id
        if fn == "sqrt" and len(node.args) == 1:
            return {k: v * Fraction(1, 2) for k, v in _dim_rel(node.args[0], names).items() if v}
        if fn in _DIMLESS_FUNCS and len(node.args) == 1:
            if _dim_rel(node.args[0], names):
                raise ValueError(f"{fn} needs a dimensionless argument")
            return {}
        if fn in names:
            return names[fn]
    raise ValueError("not a plain dimensional expression")


def _split_known(word: str, known: List[str]) -> Optional[List[str]]:
    """Split a joined identifier (e.g. pc) into known names, or None."""
    if not word or word in known:
        return [word]
    best: Dict[int, Optional[List[str]]] = {0: []}
    for i in range(len(word)):
        if best.get(i) is None:
            continue
        for name in known:
            if name and word.startswith(name, i):
                j = i + len(name)
                if j not in best or (best[j] is not None and len(best[j]) > len(best[i]) + 1):
                    best[j] = best[i] + [name]
    return best.get(len(word)) if len(best.get(len(word)) or []) > 1 else None


def _plain_expr(text: str, known: Optional[List[str]] = None) -> str:
    known = sorted(set(known or []), key=len, reverse=True)
    t = text.replace("−", "-").replace("–", "-").replace("×", "*").replace("·", "*")
    t = re.sub(r"∂²\s*([^\W\d_]\w*)\s*/\s*∂\s*([^\W\d_]\w*)\s*²", r"\1/\2**2", t)
    t = re.sub(r"∂\s*([^\W\d_]\w*)\s*/\s*∂\s*([^\W\d_]\w*)", r"\1/\2", t)
    t = re.sub(r"d²\s*([^\W\d_]\w*)\s*/\s*dt²", r"\1/t**2", t)
    t = re.sub(r"d\s*([^\W\d_]\w*)\s*/\s*dt\b", r"\1/t", t)
    t = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+", lambda m: "**(" + m.group(0).translate(_SUPERSCRIPTS) + ")", t)
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("^", "**")
    t = t.replace("√[", "sqrt(").replace("√(", "sqrt(")
    t = re.sub(r"√\s*([A-Za-z0-9_]+)", r"sqrt(\1)", t)
    t = t.replace("[", "(").replace("]", ")")
    # attach a following bare argument to a known function name: ln 2 -> ln(2)
    funcs = r"sin|cos|tan|tanh|exp|ln|log|arcsin|arccos|arctan|sqrt"
    t = re.sub(rf"\b({funcs})\s+([A-Za-z0-9_]+)", r"\1(\2)", t)
    token_re = re.compile(r"\d+(?:\.\d+)?|[^\W\d_]\w*|[+\-*/(),]")
    raw = token_re.findall(t)
    if not raw:
        return t.strip()
    # any symbol the tokenizer does not know (nabla, dots, arrows) makes the
    # clause unreadable rather than silently dropping it and testing the rest
    if "".join(raw) != re.sub(r"\s+", "", t):
        return t.strip()
    # turn joined names into products of environment names when possible
    expanded: List[str] = []
    for tok in raw:
        if tok.isidentifier() and tok not in known and tok not in _DIMLESS_FUNCS and tok not in {"sqrt"}:
            parts = _split_known(tok, known)
        else:
            parts = None
        if parts:
            for i, part in enumerate(parts):
                if i:
                    expanded.append("*")
                expanded.append(part)
        else:
            expanded.append(tok)
    # insert multiplication between adjacent operands
    out: List[str] = []
    for i, tok in enumerate(expanded):
        if out:
            prev = out[-1]
            prev_operand = prev == ")" or prev == "," or (prev and (prev[0].isdigit() or prev[0].isalpha() or prev[0] == "_"))
            next_operand = tok == "(" or (tok and (tok[0].isdigit() or tok[0].isalpha() or tok[0] == "_"))
            known_call = False
            if tok == "(" and prev in known:
                depth, end = 0, None
                for j in range(i, len(expanded)):
                    if expanded[j] == "(":
                        depth += 1
                    elif expanded[j] == ")":
                        depth -= 1
                        if depth == 0:
                            end = j
                            break
                # A(ω) is a function evaluated at ω; A(T**4 - ...) is area times a gap
                known_call = end == i + 2
            is_func_call = prev in _DIMLESS_FUNCS or prev == "sqrt" or known_call
            if prev_operand and next_operand and not (is_func_call and tok == "("):
                out.append("*")
        out.append(tok)
    return "".join(out).strip()

def _clauses(text: str) -> List[str]:
    out, start, depth, quote = [], 0, 0, None
    i = 0
    while i < len(text):
        c = text[i]
        if quote:
            if c == quote and (i == 0 or text[i - 1] != "\\"):
                quote = None
        elif c in "'\"":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth = max(0, depth - 1)
        if depth == 0 and c in ";,":
            out.append(text[start:i])
            start = i + 1
        i += 1
    out.append(text[start:])
    return [c.strip() for c in out if c.strip()]


def relation_status(eq: dict) -> Tuple[str, str]:
    """How far the relation line was actually read.

    Returns (status, detail) with status none, pass, partial, unchecked or fail.
    Only plain arithmetic and plain dimensional clauses are read. Prose, sums, integrals,
    indices and other notation are reported as not checked rather than silently passing.
    """
    text = eq.get("relation")
    if not text:
        return "none", ""
    try:
        names: Dict[str, Dim] = {}
        for e in eq["environment"]:
            k = key(e["name"])
            u = unit(e["unit"])
            if k in names and names[k] != u:
                raise ValueError(f"environment names share key '{k}' with different units")
            names[k] = u
    except (KeyError, ValueError, SyntaxError) as err:
        return "fail", f"relation not readable: {err}"
    checked = unchecked = 0
    for clause in _clauses(text):
        # treat the arrow as a mapping comparator only in pure field/quantity clauses
        parts = re.split(r"\s*(≈|≥|≤|→|=)\s*", clause)
        if len(parts) == 1:
            unchecked += 1
            continue
        ops, terms = parts[1::2], parts[0::2]
        if any(not t.strip() for t in terms):
            unchecked += 1
            continue
        nodes = []
        ok = True
        for term in terms:
            try:
                nodes.append(ast.parse(_plain_expr(term, list(names)), mode="eval").body)
            except SyntaxError:
                ok = False
                break
        if not ok:
            unchecked += 1
            continue
        # plain numbers: evaluate equality/inequality directly, not just dimensions
        vals, numeric = [], []
        for n in nodes:
            try:
                vals.append(_numeric_value(n))
                numeric.append(True)
            except (ValueError, ZeroDivisionError):
                numeric.append(False)
        if all(numeric) and len(nodes) >= 2:
            bad = any((op == "=" and abs(a - b) > 1e-12) or
                      (op == "≈" and abs(a - b) > 1e-9 * max(1.0, abs(a), abs(b))) or
                      (op == "≥" and a < b - 1e-12) or (op == "≤" and a > b + 1e-12)
                      for op, a, b in zip(ops, vals, vals[1:]))
            if bad:
                return "fail", f"relation is false: {clause}"
            checked += 1
            continue
        dims = []
        try:
            for n, is_num in zip(nodes, numeric):
                dims.append(None if is_num else _dim_rel(n, names))
        except ValueError:
            unchecked += 1
            continue
        measured = [d for d in dims if d is not None]
        bare = [_numeric_value(n) for n, is_num in zip(nodes, numeric) if is_num]
        if measured and (any(d != measured[0] for d in measured) or (measured[0] and any(bare))):
            return "fail", f"relation does not balance: {clause}"
        checked += 1
    if checked and not unchecked:
        return "pass", ""
    if checked:
        return "partial", f"{checked} clauses checked, {unchecked} not checked"
    return "unchecked", f"{unchecked} clauses not checked"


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
    status, detail = relation_status(eq)
    if status == "fail":
        out.append(detail)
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
    for note in eq.get("correction_addenda", []):
        lines.append(f"{indent}  correction {note['date']}: {note['note']}")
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
    statuses = [relation_status(e)[0] for _, e, _ in rows]
    present = sum(s != "none" for s in statuses)
    print(f"{len(rows)} equations; {sum(1 for _, e, _ in rows if e.get('rate_form'))} with a rate form; "
          f"{checked} with units checked; {sum(1 for _, e, _ in rows if e.get('correction'))} with a correction; "
          f"{sum(1 for *_, b in rows if b)} with findings")
    print(f"relation audit: {present} equations carry relation text; {sum(s == 'pass' for s in statuses)} fully checked by plain arithmetic/dimensions; "
          f"{sum(s == 'partial' for s in statuses)} partly checked; {sum(s == 'unchecked' for s in statuses)} not checked; "
          f"{sum(s == 'fail' for s in statuses)} failed. Unparsed relation clauses are NOT checked; formula and rate_form are not checked.")
    return 1 if any(b for *_, b in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
