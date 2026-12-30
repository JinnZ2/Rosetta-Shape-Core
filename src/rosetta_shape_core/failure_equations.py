# SPDX-License-Identifier: CC0-1.0
"""Failure-physics and coupled-media equation loader, validator, and auditor.

Stdlib-only module providing:
  - loading of ontology/failure_and_coupled_equations_2026-12-30.json
  - schema and provenance validation
  - lookup by mechanism (category), coupled media, and feedback loop
  - printed state_equation AST dimensional checking (listing unchecked IDs)
  - printed power_or_entropy_balance AST sign checking (listing unchecked IDs)
  - SI dimensional consistency and thermodynamic/feedback sign checks
  - plain-text reporting of environment inputs and validity limits

Usage:
    python -m rosetta_shape_core.failure_equations --list
    python -m rosetta_shape_core.failure_equations --audit
    python -m rosetta_shape_core.failure_equations --mechanism crack_growth
    python -m rosetta_shape_core.failure_equations --media thermal
    python -m rosetta_shape_core.failure_equations --positive-loops
    python -m rosetta_shape_core.failure_equations --limits EQ.FAIL.GRIFFITH_ENERGY_RELEASE
    python -m rosetta_shape_core.failure_equations --selftest
"""
from __future__ import annotations

import argparse
import ast
import json
import pathlib
import re
import sys
from typing import Any, Dict, Iterable, List, Optional, Tuple

from rosetta_shape_core.provenance import validate as validate_provenance

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_CATALOG_PATH = ROOT / "ontology" / "failure_and_coupled_equations_2026-12-30.json"

SI_BASE_DIMENSIONS = frozenset(("M", "L", "T", "Theta", "N", "I"))
VALID_LOOP_TYPES = frozenset(("positive", "negative", "mixed", "none"))

REQUIRED_EQUATION_FIELDS = (
    "id",
    "name",
    "category",
    "media_coupled",
    "state_equation",
    "power_or_entropy_balance",
    "gauge_reading",
    "variables_with_SI_units",
    "environment_inputs",
    "validity_limits",
    "breaks_when",
    "feedback_loop",
    "units_check",
    "primary_source",
)


def load_catalog(path: Optional[pathlib.Path] = None) -> Dict[str, Any]:
    """Load the dated failure-and-coupled equations JSON catalog."""
    target = pathlib.Path(path) if path is not None else DEFAULT_CATALOG_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def load_equations(path: Optional[pathlib.Path] = None) -> List[Dict[str, Any]]:
    """Return the list of equation entries from the catalog."""
    return list(load_catalog(path).get("equations", []))


# ── Dimension algebra helpers ─────────────────────────────────────

def _norm_dim(dim: Dict[str, float]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for k, v in dim.items():
        fv = float(v)
        if abs(fv) > 1e-9:
            out[k] = round(fv, 6)
    return out


def _dim_mul(a: Dict[str, float], b: Dict[str, float]) -> Dict[str, float]:
    res = dict(a)
    for k, v in b.items():
        res[k] = res.get(k, 0.0) + float(v)
    return _norm_dim(res)


def _dim_div(a: Dict[str, float], b: Dict[str, float]) -> Dict[str, float]:
    res = dict(a)
    for k, v in b.items():
        res[k] = res.get(k, 0.0) - float(v)
    return _norm_dim(res)


def _dim_pow(a: Dict[str, float], exp: float) -> Dict[str, float]:
    return _norm_dim({k: float(v) * exp for k, v in a.items()})


def _var_dims(eq: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    return {
        v["symbol"]: _norm_dim(v.get("dimension", {}))
        for v in eq.get("variables_with_SI_units", [])
        if isinstance(v, dict) and "symbol" in v and isinstance(v.get("dimension"), dict)
    }


# ── Printed equation & balance AST parsers (R4) ───────────────────

class _UnparseableError(Exception):
    pass


class _DimEvalError(Exception):
    pass


def _normalize_expr_text(expr: str) -> str:
    """Normalize mathematical ASCII notation into a Python-parseable expression."""
    s = expr.strip()
    # Replace |...| norms with abs(...)
    while "|" in s:
        m = re.search(r"\|([^|]+)\|", s)
        if not m:
            raise _UnparseableError("unmatched '|'")
        inner = m.group(1).strip()
        # Replace 'nabla x' inside norm with a single token nabla_x
        inner = re.sub(r"\bnabla\s+([A-Za-z_][A-Za-z0-9_]*)", r"nabla_\1", inner)
        s = s[: m.start()] + f"abs({inner})" + s[m.end() :]
    # Laplacian nabla^2(var) or nabla^2 var -> (var / (_LEN**2))
    s = re.sub(r"\bnabla\^2\s*\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)", r"(\1 / (_LEN**2))", s)
    s = re.sub(r"\bnabla\^2\s+([A-Za-z_][A-Za-z0-9_]*)", r"(\1 / (_LEN**2))", s)
    # Second derivatives d^2X/dt^2 -> (X / (t**2))
    s = re.sub(r"\bd\^2\s*([A-Za-z_][A-Za-z0-9_]*)\s*/\s*d([A-Za-z_][A-Za-z0-9_]*)\^2", r"(\1 / (\2**2))", s)
    # First derivatives d(var)/d(t) or dvar/dt -> (var / t)
    s = re.sub(r"\bd\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*/\s*d([A-Za-z_][A-Za-z0-9_]*)", r"(\1 / \2)", s)
    s = re.sub(r"\bd([A-Za-z_][A-Za-z0-9_]*)\s*/\s*d([A-Za-z_][A-Za-z0-9_]*)", r"(\1 / \2)", s)
    # Caret exponent -> **
    s = s.replace("^", "**")
    return s


def _eval_dim_ast(node: ast.AST, dims: Dict[str, Dict[str, float]], dimless_exponents: set[str]) -> Dict[str, float]:
    """Evaluate the SI dimension of a parsed scalar algebraic AST node."""
    if isinstance(node, ast.Expression):
        return _eval_dim_ast(node.body, dims, dimless_exponents)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return {}
        raise _UnparseableError(f"unsupported constant {node.value!r}")
    if isinstance(node, ast.Name):
        if node.id == "_LEN":
            return {"L": 1.0}
        if node.id in dims:
            return dims[node.id]
        if node.id in ("pi", "e", "nu_k", "N"):
            return {}
        raise _UnparseableError(f"unknown symbol {node.id!r}")
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, (ast.UAdd, ast.USub)):
            return _eval_dim_ast(node.operand, dims, dimless_exponents)
        raise _UnparseableError("unsupported unary op")
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Mult):
            return _dim_mul(_eval_dim_ast(node.left, dims, dimless_exponents), _eval_dim_ast(node.right, dims, dimless_exponents))
        if isinstance(node.op, ast.Div):
            return _dim_div(_eval_dim_ast(node.left, dims, dimless_exponents), _eval_dim_ast(node.right, dims, dimless_exponents))
        if isinstance(node.op, (ast.Add, ast.Sub)):
            dl = _eval_dim_ast(node.left, dims, dimless_exponents)
            dr = _eval_dim_ast(node.right, dims, dimless_exponents)
            if dl != dr:
                raise _DimEvalError(f"incompatible dimensions in +/-: {dl} vs {dr}")
            return dl
        if isinstance(node.op, ast.Pow):
            base_dim = _eval_dim_ast(node.left, dims, dimless_exponents)
            if isinstance(node.right, ast.Constant) and isinstance(node.right.value, (int, float)):
                return _dim_pow(base_dim, float(node.right.value))
            if isinstance(node.right, ast.UnaryOp) and isinstance(node.right.op, ast.USub) and isinstance(node.right.operand, ast.Constant):
                return _dim_pow(base_dim, -float(node.right.operand.value))
            # Symbolic exponent (e.g. sigma^n, (1 - omega)^q)
            exp_dim = _eval_dim_ast(node.right, dims, dimless_exponents)
            if exp_dim != {}:
                raise _DimEvalError(f"exponent must be dimensionless, got {exp_dim}")
            if base_dim == {}:
                return {}
            # Base has physical dimensions raised to symbolic exponent (e.g. sigma^n in Norton creep)
            raise _UnparseableError("symbolic exponent on dimensioned base")
        raise _UnparseableError("unsupported binary op")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and len(node.args) == 1:
        fn = node.func.id
        arg_dim = _eval_dim_ast(node.args[0], dims, dimless_exponents)
        if fn in ("exp", "ln", "log"):
            if arg_dim != {}:
                raise _DimEvalError(f"{fn}() argument must be dimensionless, got {arg_dim}")
            return {}
        if fn == "sqrt":
            return _dim_pow(arg_dim, 0.5)
        if fn == "abs":
            return arg_dim
    raise _UnparseableError("unsupported AST construct")


def audit_printed_state_equation(eq: Dict[str, Any]) -> Tuple[bool, List[str], Optional[str]]:
    """
    Parse and dimensionally verify the printed eq['state_equation'] string.
    Returns (was_checked, errors, unchecked_reason).
    """
    eq_id = eq.get("id", "<unknown>")
    raw = str(eq.get("state_equation", "")).strip()
    # Take the primary leading equation clause before ';' or ', with' or ', where'
    clause = re.split(r";|,\s+with\b|,\s+where\b", raw, maxsplit=1)[0].strip()
    # Strip optional leading prose label ending in ':' (e.g. "Global load sharing (GLS): ")
    if ":" in clause and "=" in clause and clause.index(":") < clause.index("="):
        clause = clause.split(":", 1)[1].strip()
    # Reject inequalities, integral/summation/partial prose, or non-Laplacian nabla
    clause_no_lap = re.sub(r"\bnabla\^2\b", "", clause)
    if any(tok in clause_no_lap for tok in (">=", "<=", ">", "<", "nabla", "integral", "sum_", "partial", "when ")):
        return False, [], "contains inequality, vector operator, summation, or prose"
    if "=" not in clause:
        return False, [], "no top-level equality"

    parts = [p.strip() for p in clause.split("=")]
    if len(parts) < 2:
        return False, [], "could not split LHS = RHS"

    dims = _var_dims(eq)
    # Allow S_e to share S dimension and sigma_e(T) -> sigma_e
    if "S" in dims and "S_e" not in dims:
        dims["S_e"] = dims["S"]
    dimless_exps = {k for k, v in dims.items() if v == {}}

    evaluated: List[Tuple[str, Dict[str, float]]] = []
    last_reason = None
    for part in parts:
        part_clean = re.sub(r"\bsigma_e\(\s*T\s*\)", "sigma_e", part)
        try:
            norm = _normalize_expr_text(part_clean)
            tree = ast.parse(norm, mode="eval")
            d = _eval_dim_ast(tree, dims, dimless_exps)
            evaluated.append((part, d))
        except _DimEvalError as exc:
            return True, [f"{eq_id}: printed state_equation dimensional error in {part!r}: {exc}"], None
        except (_UnparseableError, SyntaxError) as exc:
            last_reason = f"unparseable state_equation term {part!r}: {exc}"

    if len(evaluated) < 2:
        return False, [], last_reason or "fewer than 2 parseable sides"

    errors: List[str] = []
    lhs_str, lhs_dim = evaluated[0]
    for rhs_str, rhs_dim in evaluated[1:]:
        if lhs_dim != rhs_dim:
            errors.append(
                f"{eq_id}: printed state_equation dimensional mismatch: "
                f"{lhs_str!r} has {lhs_dim} != {rhs_str!r} has {rhs_dim}"
            )
    return True, errors, None


# Symbols treated as strictly positive physical quantities in dissipation sign checks
_POSITIVE_SYMBOLS = frozenset((
    "T", "sigma", "A", "B", "k_perm", "eta_l", "V_por", "mu", "sigma_n", "V",
    "F_N", "K", "H", "tau", "eps", "omega", "t", "Y_d", "E", "sigma_e", "k",
    "M_mob", "c", "A_rxn", "xi", "R", "Q", "m", "n", "q",
))


def _eval_sign_ast(node: ast.AST) -> int:
    """
    Evaluate guaranteed sign of an expression:
      +1 = guaranteed positive/nonnegative
      -1 = guaranteed negative/nonpositive (strictly negated positive form)
       0 = indefinite (e.g. a - b difference or unknown symbol)
    """
    if isinstance(node, ast.Expression):
        return _eval_sign_ast(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return 1 if node.value > 0 else (-1 if node.value < 0 else 0)
        return 0
    if isinstance(node, ast.Name):
        return 1 if node.id in _POSITIVE_SYMBOLS else 0
    if isinstance(node, ast.UnaryOp):
        s = _eval_sign_ast(node.operand)
        if isinstance(node.op, ast.USub):
            return -s
        if isinstance(node.op, ast.UAdd):
            return s
        return 0
    if isinstance(node, ast.BinOp):
        sl = _eval_sign_ast(node.left)
        sr = _eval_sign_ast(node.right)
        if isinstance(node.op, (ast.Mult, ast.Div)):
            return sl * sr
        if isinstance(node.op, ast.Add):
            if sl == 1 and sr == 1:
                return 1
            if sl == -1 and sr == -1:
                return -1
            return 0
        if isinstance(node.op, ast.Sub):
            if sl == 1 and sr == -1:
                return 1
            if sl == -1 and sr == 1:
                return -1
            return 0
        if isinstance(node.op, ast.Pow):
            # Even integer power of any real expression is >= 0
            if isinstance(node.right, ast.Constant) and isinstance(node.right.value, int) and node.right.value % 2 == 0:
                return 1
            if sl == 1:
                return 1
            return 0
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.func.id in ("exp", "abs", "sqrt"):
            return 1
    return 0


def audit_printed_balance(eq: Dict[str, Any]) -> Tuple[bool, List[str], Optional[str]]:
    """
    Parse and verify thermodynamic sign (and embedded scalar equalities such as B_w = ...)
    in the printed eq['power_or_entropy_balance'] string.
    Returns (was_checked, errors, unchecked_reason).
    """
    eq_id = eq.get("id", "<unknown>")
    raw = str(eq.get("power_or_entropy_balance", "")).strip()
    errors: List[str] = []
    checked_any = False

    # 1. Catch any explicit negative-entropy claim like "dS_gen/dt <= 0" or "< 0"
    if re.search(r"(dS_gen/dt|s_gen_dot|dS_gen/dN)[^;]*<=\s*0", raw) or re.search(
        r"(dS_gen/dt|s_gen_dot|dS_gen/dN)[^;]*<\s*0", raw
    ):
        return True, [f"{eq_id}: printed power_or_entropy_balance claims non-positive entropy generation"], None

    # 2. Check all "... = <expr> >= 0" dissipation chains
    # Find the substring ending in ">= 0" in each semicolon-separated clause
    clauses = [c.strip() for c in raw.split(";")]
    for clause in clauses:
        m = re.search(r"(T\s*\*\s*(?:dS_gen/dt|s_gen_dot)|dS_gen/dt|dS_gen/dN)\s*=\s*(.+?)\s*>=\s*0", clause)
        if not m:
            continue
        rhs_chain = m.group(2).strip()
        # Strip trailing parenthetical prose if any
        rhs_parts = [p.strip() for p in rhs_chain.split("=")]
        for part in rhs_parts:
            if any(tok in part for tok in ("integral(", "sum_", "{", ":")):
                continue
            try:
                norm = _normalize_expr_text(part)
                tree = ast.parse(norm, mode="eval")
                sign = _eval_sign_ast(tree)
                checked_any = True
                if sign == -1:
                    errors.append(
                        f"{eq_id}: printed power_or_entropy_balance asserts {part!r} >= 0, "
                        f"but expression is guaranteed negative/non-positive"
                    )
            except (_UnparseableError, SyntaxError):
                continue

    # 3. Check any explicit secondary algebraic equality like "B_w = K * T / (mu * H)"
    dims = _var_dims(eq)
    dimless_exps = {k for k, v in dims.items() if v == {}}
    for clause in clauses:
        for m_eq in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^;,]+)", clause):
            lhs_sym = m_eq.group(1).strip()
            rhs_expr = re.sub(r"\s*\((?:units|where|local|integrated|within)[^)]*\)\s*$", "", m_eq.group(2)).strip()
            if lhs_sym in dims and rhs_expr and ">=" not in rhs_expr and "<=" not in rhs_expr:
                try:
                    norm = _normalize_expr_text(rhs_expr)
                    tree = ast.parse(norm, mode="eval")
                    r_dim = _eval_dim_ast(tree, dims, dimless_exps)
                    checked_any = True
                    if dims[lhs_sym] != r_dim:
                        errors.append(
                            f"{eq_id}: printed balance identity {lhs_sym} = {rhs_expr!r} "
                            f"dimensional mismatch: {dims[lhs_sym]} != {r_dim}"
                        )
                except _DimEvalError as exc:
                    checked_any = True
                    errors.append(f"{eq_id}: printed balance dimensional error in {rhs_expr!r}: {exc}")
                except (_UnparseableError, SyntaxError):
                    pass

    if not checked_any:
        return False, errors, "balance uses integral, summation, tensor/bracket notation, or prose"
    return True, errors, None


# ── Explicit variable-table dimensional identities ────────────────

def _dimensional_identities(eq_id: str, d: Dict[str, Dict[str, float]]) -> List[Tuple[str, Dict[str, float], Dict[str, float]]]:
    if eq_id == "EQ.FAIL.GRIFFITH_ENERGY_RELEASE":
        return [
            ("G == Pi / A", d["G"], _dim_div(d["Pi"], d["A"])),
            ("G == G_c", d["G"], d["G_c"]),
        ]
    if eq_id == "EQ.FAIL.NORTON_POWER_LAW_CREEP":
        return [
            ("Q / (R * T) == dimensionless", _dim_div(d["Q"], _dim_mul(d["R"], d["T"])), {}),
        ]
    if eq_id == "EQ.FAIL.DIETERICH_RUINA_RATE_STATE_FRICTION":
        return [
            ("V / V_0 == dimensionless", _dim_div(d["V"], d["V_0"]), {}),
            ("V_0 * theta / D_c == dimensionless", _dim_div(_dim_mul(d["V_0"], d["theta"]), d["D_c"]), {}),
            ("V * theta / D_c == dimensionless", _dim_div(_dim_mul(d["V"], d["theta"]), d["D_c"]), {}),
        ]
    if eq_id == "EQ.FAIL.ARCHARD_WEAR":
        ids = [
            ("V_w / t == (F_N * V) / H", _dim_div(d["V_w"], d["t"]), _dim_div(_dim_mul(d["F_N"], d["V"]), d["H"])),
        ]
        if all(k in d for k in ("B_w", "K", "T", "mu", "H")):
            ids.append(("B_w == K * T / (mu * H)", d["B_w"], _dim_div(_dim_mul(d["K"], d["T"]), _dim_mul(d["mu"], d["H"]))))
        return ids
    if eq_id == "EQ.FAIL.COUSSY_POROMECHANICAL_CRYOSUCTION":
        return [
            ("Delta_p_cryo == Delta_s_f * T", d["Delta_p_cryo"], _dim_mul(d["Delta_s_f"], d["T"])),
            ("T_m == T", d["T_m"], d["T"]),
        ]
    if eq_id == "EQ.FAIL.PORE_ICE_CRACKING_BALANCE":
        return [
            ("K_I == p_i * sqrt(a)", d["K_I"], _dim_mul(d["p_i"], _dim_pow(d["a"], 0.5))),
            ("K_I == K_Ic", d["K_I"], d["K_Ic"]),
            ("p_i == sigma_n", d["p_i"], d["sigma_n"]),
        ]
    if eq_id == "EQ.FAIL.NPW_DIELECTRIC_BREAKDOWN":
        return [
            ("E_i == phi / L_tree", d["E_i"], _dim_div(d["phi"], d["L_tree"])),
        ]
    if eq_id == "EQ.FAIL.ELECTRO_THERMAL_BREAKDOWN_COUPLING":
        lhs_heat = _dim_div(_dim_mul(_dim_mul(d["rho"], d["C"]), d["T"]), d["t"])
        joule = _dim_mul(d["sigma_e"], _dim_pow(d["E"], 2.0))
        return [
            ("rho * C * T / t == sigma_e * E^2", lhs_heat, joule),
        ]
    if eq_id == "EQ.FAIL.FIBER_BUNDLE_LOAD_SHARING":
        return [
            ("sigma_eff == F / A_f", d["sigma_eff"], _dim_div(d["F"], d["A_f"])),
        ]
    if eq_id == "EQ.COUPLED.BOULANGER_CHRYSOCHOOS_HEAT":
        lhs_t = _dim_div(_dim_mul(_dim_mul(d["rho"], d["C"]), d["theta_T"]), d["t"])
        lhs_tau = _dim_div(_dim_mul(_dim_mul(d["rho"], d["C"]), d["theta_T"]), d["tau_th"])
        return [
            ("rho * C * theta_T / t == d_1", lhs_t, d["d_1"]),
            ("rho * C * theta_T / tau_th == s_the", lhs_tau, d["s_the"]),
            ("d_1 == s_the", d["d_1"], d["s_the"]),
        ]
    if eq_id == "EQ.COUPLED.DEGRADATION_ENTROPY_THEOREM":
        return [
            ("B_i * S_gen_i / t == w / t", _dim_div(_dim_mul(d["B_i"], d["S_gen_i"]), d["t"]), _dim_div(d["w"], d["t"])),
        ]
    if eq_id == "EQ.COUPLED.BOND_GRAPH_THERMAL_PORT_HAMILTONIAN":
        return [
            ("T * S / t == Q_dot", _dim_div(_dim_mul(d["T"], d["S"]), d["t"]), d["Q_dot"]),
            ("H / t == Q_dot", _dim_div(d["H"], d["t"]), d["Q_dot"]),
        ]
    if eq_id == "EQ.COUPLED.CHEMICAL_AFFINITY_MOLAR_RATE":
        return [
            ("mu_k * n_k / t == W_chem", _dim_div(_dim_mul(d["mu_k"], d["n_k"]), d["t"]), d["W_chem"]),
            ("A_rxn * xi / t == W_chem", _dim_div(_dim_mul(d["A_rxn"], d["xi"]), d["t"]), d["W_chem"]),
        ]
    if eq_id == "EQ.COUPLED.CHEMO_MECHANICAL_COUPLING":
        return [
            ("Omega_m * sigma_h == mu_chem", _dim_mul(d["Omega_m"], d["sigma_h"]), d["mu_chem"]),
        ]
    if eq_id == "EQ.COUPLED.ELECTRO_THERMO_MECHANICAL_COUPLING":
        return [
            ("J * E == d_1", _dim_mul(d["J"], d["E"]), d["d_1"]),
            ("alpha_th * T == eps", _dim_mul(d["alpha_th"], d["T"]), d["eps"]),
        ]
    if eq_id == "EQ.COUPLED.POSITIVE_FEEDBACK_DAMAGE_LOOP":
        return [
            ("F_rate == omega / t", d["F_rate"], _dim_div(d["omega"], d["t"])),
            ("L_gain == F_rate / omega", d["L_gain"], _dim_div(d["F_rate"], d["omega"])),
        ]
    return []


# ── Validators & Auditors ─────────────────────────────────────────

def check_dimensions(eq: Dict[str, Any]) -> List[str]:
    """Validate SI dimension tags, variable identities, and parsed printed state_equation."""
    eq_id = eq.get("id", "<unknown>")
    errors: List[str] = []
    vars_list = eq.get("variables_with_SI_units", [])
    if not isinstance(vars_list, list) or not vars_list:
        return [f"{eq_id}: variables_with_SI_units must be a non-empty list"]

    for v in vars_list:
        if not isinstance(v, dict):
            errors.append(f"{eq_id}: variable entry is not an object")
            continue
        sym = v.get("symbol", "?")
        for req in ("symbol", "name", "unit", "dimension"):
            if req not in v:
                errors.append(f"{eq_id}: variable {sym!r} missing {req!r}")
        dim = v.get("dimension")
        if not isinstance(dim, dict):
            errors.append(f"{eq_id}: variable {sym!r} dimension must be an object")
            continue
        for base_k, exp_val in dim.items():
            if base_k not in SI_BASE_DIMENSIONS:
                errors.append(f"{eq_id}: variable {sym!r} uses unknown SI base {base_k!r}")
            if not isinstance(exp_val, (int, float)):
                errors.append(f"{eq_id}: variable {sym!r} exponent for {base_k!r} is not numeric")

    if errors:
        return errors

    d = _var_dims(eq)
    for desc, lhs, rhs in _dimensional_identities(eq_id, d):
        if lhs != rhs:
            errors.append(f"{eq_id}: dimensional mismatch in {desc}: LHS={lhs} vs RHS={rhs}")

    _checked, printed_errs, _reason = audit_printed_state_equation(eq)
    errors.extend(printed_errs)
    return errors


def check_sign_loops(eq: Dict[str, Any]) -> List[str]:
    """Verify printed power_or_entropy_balance sign and feedback-loop consistency."""
    eq_id = eq.get("id", "<unknown>")
    errors: List[str] = []

    balance = str(eq.get("power_or_entropy_balance", ""))
    if not any(tok in balance for tok in (">= 0", "dS_gen", "s_gen_dot", "d_1", "dissipation")):
        errors.append(f"{eq_id}: power_or_entropy_balance does not state a thermodynamic sign or dissipation balance")

    _checked, bal_errs, _reason = audit_printed_balance(eq)
    errors.extend(bal_errs)

    fb = eq.get("feedback_loop")
    if not isinstance(fb, dict):
        return errors + [f"{eq_id}: feedback_loop must be an object"]

    loop_type = fb.get("loop_type")
    has_pos = fb.get("has_positive_feedback")
    chain = fb.get("sign_chain")

    if loop_type not in VALID_LOOP_TYPES:
        errors.append(f"{eq_id}: feedback_loop.loop_type {loop_type!r} not in {sorted(VALID_LOOP_TYPES)}")
    if not isinstance(has_pos, bool):
        errors.append(f"{eq_id}: feedback_loop.has_positive_feedback must be bool")
    if not isinstance(chain, list) or len(chain) < 3:
        errors.append(f"{eq_id}: feedback_loop.sign_chain must list at least 3 linked steps")
    if loop_type == "positive" and has_pos is not True:
        errors.append(f"{eq_id}: loop_type='positive' requires has_positive_feedback=True")
    if loop_type in ("negative", "none") and has_pos is not False:
        errors.append(f"{eq_id}: loop_type={loop_type!r} requires has_positive_feedback=False")
    if loop_type == "positive" and isinstance(chain, list) and chain:
        if "(+)" not in str(chain[-1]):
            errors.append(f"{eq_id}: positive feedback sign_chain must close with a (+) amplifying step")

    return errors


def validate_equation(eq: Dict[str, Any], valid_categories: Optional[Iterable[str]] = None) -> List[str]:
    """Validate one equation entry against the Rosetta failure/coupled schema."""
    eq_id = eq.get("id", "<missing-id>")
    errors: List[str] = []

    for f in REQUIRED_EQUATION_FIELDS:
        if f not in eq:
            errors.append(f"{eq_id}: missing required field {f!r}")
        elif isinstance(eq[f], str) and not eq[f].strip():
            errors.append(f"{eq_id}: empty string field {f!r}")

    if valid_categories is not None and eq.get("category") not in set(valid_categories):
        errors.append(f"{eq_id}: category {eq.get('category')!r} not in catalog categories")

    media = eq.get("media_coupled")
    if not isinstance(media, list) or len(media) < 2:
        errors.append(f"{eq_id}: media_coupled must list at least 2 coupled media/domains")

    env = eq.get("environment_inputs")
    if not isinstance(env, list) or not env:
        errors.append(f"{eq_id}: environment_inputs must be a non-empty list")
    else:
        for item in env:
            if not isinstance(item, dict) or not all(k in item for k in ("symbol", "what", "unit")):
                errors.append(f"{eq_id}: environment_inputs entry must have symbol, what, unit")

    src = eq.get("primary_source")
    if not isinstance(src, dict):
        errors.append(f"{eq_id}: primary_source must be an object")
    else:
        if not str(src.get("citation", "")).strip():
            errors.append(f"{eq_id}: primary_source.citation is empty")
        url = str(src.get("url", ""))
        if not (url.startswith("https://") or url.startswith("http://")):
            errors.append(f"{eq_id}: primary_source.url must be an http(s) URL")

    errors.extend(check_dimensions(eq))
    errors.extend(check_sign_loops(eq))
    return errors


def audit_catalog(catalog: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Validate the entire catalog and report explicitly which printed state_equations
    and power_or_entropy_balances were parsed vs left unchecked.
    """
    cat = load_catalog() if catalog is None else catalog
    errors: List[str] = []

    for top in ("schema_version", "date", "license", "provenance", "categories", "equations"):
        if top not in cat:
            errors.append(f"catalog: missing top-level field {top!r}")

    errors.extend(validate_provenance(cat.get("provenance"), where="catalog"))

    categories = cat.get("categories", [])
    equations = cat.get("equations", [])
    if not isinstance(equations, list) or not equations:
        return {
            "errors": errors + ["catalog: equations must be a non-empty list"],
            "checked_state_equations": [],
            "unchecked_state_equations": [],
            "checked_balances": [],
            "unchecked_balances": [],
            "clean": False,
        }

    checked_state: List[str] = []
    unchecked_state: List[Dict[str, str]] = []
    checked_bal: List[str] = []
    unchecked_bal: List[Dict[str, str]] = []

    seen_ids = set()
    for eq in equations:
        eq_id = eq.get("id", "<missing-id>")
        if eq_id in seen_ids:
            errors.append(f"catalog: duplicate equation id {eq_id!r}")
        seen_ids.add(eq_id)
        errors.extend(validate_equation(eq, valid_categories=categories))

        st_ok, _st_errs, st_reason = audit_printed_state_equation(eq)
        if st_ok:
            checked_state.append(eq_id)
        else:
            unchecked_state.append({"id": eq_id, "reason": st_reason or "unparsed"})

        bal_ok, _bal_errs, bal_reason = audit_printed_balance(eq)
        if bal_ok:
            checked_bal.append(eq_id)
        else:
            unchecked_bal.append({"id": eq_id, "reason": bal_reason or "unparsed"})

    return {
        "errors": errors,
        "checked_state_equations": checked_state,
        "unchecked_state_equations": unchecked_state,
        "checked_balances": checked_bal,
        "unchecked_balances": unchecked_bal,
        "clean": not errors,
    }


def validate_catalog(catalog: Optional[Dict[str, Any]] = None) -> List[str]:
    """Validate the entire catalog file. Empty return = valid."""
    return audit_catalog(catalog)["errors"]


# ── Lookups ───────────────────────────────────────────────────────

def get_equation(eq_id: str, equations: Optional[List[Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    """Retrieve one equation by exact ID."""
    eqs = load_equations() if equations is None else equations
    for eq in eqs:
        if eq.get("id") == eq_id:
            return eq
    return None


def lookup_by_mechanism(mechanism: str, equations: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Find equations matching a category/mechanism name (case-insensitive substring)."""
    eqs = load_equations() if equations is None else equations
    key = mechanism.strip().lower()
    if not key:
        return []
    return [
        eq for eq in eqs
        if key in eq.get("category", "").lower() or key in eq.get("name", "").lower()
    ]


def lookup_by_media(media_term: str, equations: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Find equations coupling a given physical medium/domain (case-insensitive substring)."""
    eqs = load_equations() if equations is None else equations
    key = media_term.strip().lower()
    if not key:
        return []
    return [
        eq for eq in eqs
        if any(key in m.lower() for m in eq.get("media_coupled", []))
    ]


def lookup_by_loop(
    loop_type: Optional[str] = None,
    *,
    positive_feedback_only: bool = False,
    equations: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Find equations by feedback loop type or positive-feedback flag."""
    eqs = load_equations() if equations is None else equations
    out: List[Dict[str, Any]] = []
    for eq in eqs:
        fb = eq.get("feedback_loop", {})
        if positive_feedback_only and not fb.get("has_positive_feedback"):
            continue
        if loop_type is not None and fb.get("loop_type") != loop_type:
            continue
        out.append(eq)
    return out


# ── Reporting (plain text, mobile-friendly) ───────────────────────

def format_environment_and_limits(eq: Dict[str, Any]) -> str:
    """Format explicit environment inputs and validity limits for one equation."""
    lines = [
        f"ID: {eq['id']}",
        f"Name: {eq['name']}",
        f"Category: {eq['category']}",
        f"Media coupled: {', '.join(eq['media_coupled'])}",
        f"State equation (rate form): {eq['state_equation']}",
        f"Power/entropy balance: {eq['power_or_entropy_balance']}",
        f"Gauge reading: {eq['gauge_reading']}",
        "Environment inputs:",
    ]
    for env in eq.get("environment_inputs", []):
        lines.append(f"  - {env['symbol']} ({env['unit']}): {env['what']}")
    lines.append(f"Validity limits: {eq['validity_limits']}")
    lines.append(f"Breaks when: {eq['breaks_when']}")
    fb = eq.get("feedback_loop", {})
    lines.append(
        f"Feedback loop ({fb.get('loop_type', '?')}, positive={fb.get('has_positive_feedback')}): "
        + " -> ".join(fb.get("sign_chain", []))
    )
    src = eq.get("primary_source", {})
    lines.append(f"Source: {src.get('citation', '')} [{src.get('url', '')}]")
    return "\n".join(lines)


def report_environment_and_limits(equations: Optional[List[Dict[str, Any]]] = None) -> str:
    """Generate a plain-text report of environment inputs and validity limits for all equations."""
    eqs = load_equations() if equations is None else equations
    return "\n\n".join(format_environment_and_limits(eq) for eq in eqs)


# ── Selftest & CLI ────────────────────────────────────────────────

def selftest() -> List[str]:
    """Run built-in self-checks. Returns list of failures (empty = OK)."""
    fails: List[str] = []
    cat = load_catalog()
    val_errs = validate_catalog(cat)
    if val_errs:
        fails.extend(val_errs)
    if len(cat.get("equations", [])) < 19:
        fails.append(f"expected at least 19 equations, got {len(cat.get('equations', []))}")
    if not lookup_by_mechanism("crack_growth"):
        fails.append("lookup_by_mechanism('crack_growth') returned empty")
    if not lookup_by_media("thermal"):
        fails.append("lookup_by_media('thermal') returned empty")
    if len(lookup_by_loop(positive_feedback_only=True)) < 8:
        fails.append("expected at least 8 positive-feedback equations")
    return fails


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Failure-physics and coupled-media equation catalog")
    ap.add_argument("--list", action="store_true", help="list all equations")
    ap.add_argument("--audit", action="store_true", help="validate schema, printed equations/balances, dimensions, and sign loops")
    ap.add_argument("--mechanism", help="lookup equations by mechanism/category")
    ap.add_argument("--media", help="lookup equations by coupled medium")
    ap.add_argument("--positive-loops", action="store_true", help="list positive-feedback equations")
    ap.add_argument("--limits", nargs="?", const="ALL", help="print environment inputs and validity limits (ID or ALL)")
    ap.add_argument("--json", action="store_true", help="machine-readable JSON output")
    ap.add_argument("--selftest", action="store_true", help="run built-in self-test")
    args = ap.parse_args(argv)

    if args.selftest:
        fails = selftest()
        for f in fails:
            print(f"FAIL  {f}")
        print("failure_equations: OK" if not fails else f"failure_equations: {len(fails)} FAILED")
        return 1 if fails else 0

    if args.audit:
        report = audit_catalog()
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            for e in report["errors"]:
                print(f"  ERROR  {e}")
            print(
                f"printed state_equation parsed: {len(report['checked_state_equations'])} checked, "
                f"{len(report['unchecked_state_equations'])} unchecked"
            )
            for item in report["unchecked_state_equations"]:
                print(f"  UNCHECKED_STATE_EQ  {item['id']} ({item['reason']})")
            print(
                f"printed balance parsed: {len(report['checked_balances'])} checked, "
                f"{len(report['unchecked_balances'])} unchecked"
            )
            for item in report["unchecked_balances"]:
                print(f"  UNCHECKED_BALANCE   {item['id']} ({item['reason']})")
            print("audit: CLEAN" if report["clean"] else f"audit: {len(report['errors'])} error(s)")
        return 0 if report["clean"] else 1

    if args.mechanism:
        hits = lookup_by_mechanism(args.mechanism)
        if args.json:
            print(json.dumps(hits, indent=2))
        else:
            for eq in hits:
                print(f"{eq['id']}  [{eq['category']}]  {eq['name']}")
        return 0 if hits else 1

    if args.media:
        hits = lookup_by_media(args.media)
        if args.json:
            print(json.dumps(hits, indent=2))
        else:
            for eq in hits:
                print(f"{eq['id']}  [{', '.join(eq['media_coupled'])}]  {eq['name']}")
        return 0 if hits else 1

    if args.positive_loops:
        hits = lookup_by_loop(positive_feedback_only=True)
        if args.json:
            print(json.dumps(hits, indent=2))
        else:
            for eq in hits:
                chain = " -> ".join(eq["feedback_loop"]["sign_chain"])
                print(f"{eq['id']}: {chain}")
        return 0

    if args.limits:
        if args.limits == "ALL":
            print(report_environment_and_limits())
            return 0
        eq = get_equation(args.limits)
        if eq is None:
            print(f"not found: {args.limits}", file=sys.stderr)
            return 1
        print(format_environment_and_limits(eq))
        return 0

    eqs = load_equations()
    if args.json:
        print(json.dumps(eqs, indent=2))
    else:
        for eq in eqs:
            print(f"{eq['id']}  [{eq['category']}]  {eq['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
