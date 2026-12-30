# SPDX-License-Identifier: CC0-1.0
"""Failure-physics and coupled-media equation loader, validator, and auditor.

Stdlib-only module providing:
  - loading of ontology/failure_and_coupled_equations_2026-12-30.json
  - schema and provenance validation
  - lookup by mechanism (category), coupled media, and feedback loop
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
import json
import pathlib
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


# Explicit algebraic dimensional identities verified per equation ID.
# Each entry maps equation ID -> list of (description, lhs_fn(dims), rhs_fn(dims)).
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
        return [
            ("V_w / t == (F_N * V) / H", _dim_div(d["V_w"], d["t"]), _dim_div(_dim_mul(d["F_N"], d["V"]), d["H"])),
        ]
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
    """Validate SI dimension tags and algebraic dimensional identities."""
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
    return errors


def check_sign_loops(eq: Dict[str, Any]) -> List[str]:
    """Verify thermodynamic entropy/dissipation sign and feedback-loop consistency."""
    eq_id = eq.get("id", "<unknown>")
    errors: List[str] = []

    balance = str(eq.get("power_or_entropy_balance", ""))
    if not any(tok in balance for tok in (">= 0", "dS_gen", "d_1", "dissipation")):
        errors.append(f"{eq_id}: power_or_entropy_balance does not state a thermodynamic sign or dissipation balance")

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


def validate_catalog(catalog: Optional[Dict[str, Any]] = None) -> List[str]:
    """Validate the entire catalog file. Empty return = valid."""
    cat = load_catalog() if catalog is None else catalog
    errors: List[str] = []

    for top in ("schema_version", "date", "license", "provenance", "categories", "equations"):
        if top not in cat:
            errors.append(f"catalog: missing top-level field {top!r}")

    errors.extend(validate_provenance(cat.get("provenance"), where="catalog"))

    categories = cat.get("categories", [])
    equations = cat.get("equations", [])
    if not isinstance(equations, list) or not equations:
        return errors + ["catalog: equations must be a non-empty list"]

    seen_ids = set()
    for eq in equations:
        eq_id = eq.get("id")
        if eq_id in seen_ids:
            errors.append(f"catalog: duplicate equation id {eq_id!r}")
        seen_ids.add(eq_id)
        errors.extend(validate_equation(eq, valid_categories=categories))

    return errors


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
    ap.add_argument("--audit", action="store_true", help="validate schema, dimensions, and sign loops")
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
        errs = validate_catalog()
        if args.json:
            print(json.dumps({"errors": errs, "clean": not errs}, indent=2))
        else:
            for e in errs:
                print(f"  ERROR  {e}")
            print("audit: CLEAN" if not errs else f"audit: {len(errs)} error(s)")
        return 1 if errs else 0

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
