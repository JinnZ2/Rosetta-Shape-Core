# SPDX-License-Identifier: CC0-1.0
"""T2 — families: the physics base the operator is denominated in.

A family is one physical term. Nothing else. The nine seeded here are the
loads a body is under continuously from birth: gravity, pressure, gradient,
diffusion, thermal exchange, flow, resonance, phase, strain.

PROVENANCE OF THE SEED LIST — read this before using it
    The nine below came in with the build specification (provenance
    concept=SPEC, record=MODEL). They are not the repo author's own family
    set. That set is outstanding, and the seed list is a working stand-in
    until it arrives: correct against it, do not treat it as the base.
    ``register_family()`` is how the author's terms enter, and it requires
    a provenance block like everything else here.

EQUATIONS (2026-12-29)
    Each seed family carries one equation: the relation, its rate form, what
    it depends on, and where it holds. They were written by a model for this
    stand-in list. They do not make the list the author's set.

GROUNDING
    The vocabulary is proprioception-derived. The transducer that produced it
    was calibrated by these terms before any symbolic layer existed, so an
    entry written in this vocabulary is denominated in physics by
    construction — not by analogy drawn after the fact. That is the whole
    claim, and it is a claim about the instrument, not about resemblance.

FALSIFIER (stated, not defended)
    Every family must decompose to named physical terms. A family that cannot
    is mis-filed. ``audit_families()`` is that check. It is an audit, run
    against this file, and a finding is a correction to make here — not
    something to argue with.

CONSTRAINTS (repo-wide, restated per file)
    - no "about the author" / working-style section, in this or any file
    - entries are markers to explore, not positions defended; the correct
      response to one is: test fit / extend / report break
    - no moral labels in data structures, no intent attribution

Usage:
    python -m rosetta_shape_core.families --list
    python -m rosetta_shape_core.families --audit
    python -m rosetta_shape_core.families --term gravity
    python -m rosetta_shape_core.families --selftest
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Iterable, List, Optional

from rosetta_shape_core.equations import findings as equation_findings
from rosetta_shape_core.equations import format_equation
from rosetta_shape_core.provenance import MODEL, SPEC
from rosetta_shape_core.provenance import make as make_provenance
from rosetta_shape_core.provenance import validate as validate_provenance

# ── the lexicon a family must decompose into ──────────────────────
#
# Named physical terms only: SI base quantities and named derived
# quantities. If a decomposition token is not in here, the family is
# mis-filed or the lexicon is short a term — both are findings.

BASE_TERMS = (
    "mass",
    "length",
    "time",
    "temperature",
    "amount_of_substance",
    "electric_charge",
)

DERIVED_TERMS = (
    "acceleration",
    "angular_frequency",
    "area",
    "chemical_potential",
    "concentration",
    "damping_coefficient",
    "density",
    "diffusivity",
    "displacement",
    "elastic_modulus",
    "energy",
    "entropy",
    "flux",
    "force",
    "free_energy",
    "frequency",
    "gravitational_field",
    "heat_capacity",
    "latent_heat",
    "momentum",
    "power",
    "pressure",
    "stress",
    "surface_tension",
    "thermal_conductivity",
    "velocity",
    "viscosity",
    "volume",
    "work",
)

PHYSICAL_TERMS = frozenset(BASE_TERMS + DERIVED_TERMS)


@dataclass(frozen=True)
class Family:
    """One physical term, plus the named terms it decomposes to."""

    id: str
    term: str
    decomposition: tuple = ()
    aliases: tuple = ()
    note: str = ""
    provenance: Dict[str, Any] = field(default_factory=dict)
    equations: tuple = ()

    def to_dict(self) -> dict:
        return asdict(self)


_SEED_PROVENANCE = make_provenance(
    SPEC, MODEL,
    note="family named in the build spec; the physical term and its decomposition written during the build",
)


def _eq(name: str, relation: str, rate_form: str, environment: Iterable[tuple], units_check: str,
        safe: str, breaks: str) -> Dict[str, Any]:
    """One equation, in the fields rosetta_shape_core.equations reads."""
    return {
        "name": name, "relation": relation, "rate_form": rate_form,
        "environment": [{"name": n, "what": w, "unit": u} for n, w, u in environment],
        "zones": {"safe": safe, "breaks": breaks}, "units_check": units_check,
    }


def _f(id_: str, term: str, decomposition: Iterable[str], aliases: Iterable[str] = (), note: str = "",
       provenance: Optional[Dict[str, Any]] = None, equations: Iterable[Dict[str, Any]] = ()) -> Family:
    return Family(id_, term, tuple(decomposition), tuple(aliases), note,
                  dict(provenance or _SEED_PROVENANCE), tuple(equations))


SEED_FAMILIES: List[Family] = [
    _f(
        "GRAVITY_LOAD",
        "body force acting on every element of a mass, and the load path that carries it",
        ["mass", "acceleration", "force", "gravitational_field", "length", "stress"],
        ["gravity", "load", "weight"],
        note="constant, unshielded, and the same term for grass, crystal and body",
        equations=[_eq(
            "weight and column stress",
            "F = m g; σ = ρ g h at the foot of an upright column",
            "m dv/dt = m g - N",
            [("F", "weight", "N"),
             ("m", "mass", "kg"),
             ("g", "local gravity", "m/s^2"),
             ("σ", "stress at the foot", "Pa"),
             ("ρ", "density", "kg/m^3"),
             ("h", "height of the column", "m"),
             ("v", "velocity", "m/s"),
             ("N", "support force from below", "N"),
             ("t", "time", "s")],
            "F ~ m*g ~ m*v/t ~ N ~ σ*F/(ρ*g*h)",
            safe="Near the ground, uniform column, load along its axis.",
            breaks="Heights where g changes, or a slender column that buckles.",
        )],
    ),
    _f(
        "PRESSURE",
        "normal force per unit area transmitted through a medium",
        ["force", "area", "energy", "volume"],
        ["compression"],
        equations=[_eq(
            "pressure and its work",
            "p = F/A; dW = p dV",
            "dW/dt = p dV/dt",
            [("p", "pressure", "Pa"),
             ("F", "force square to the surface", "N"),
             ("A", "area", "m^2"),
             ("W", "work done by the medium", "J"),
             ("V", "volume", "m^3"),
             ("t", "time", "s")],
            "p ~ F/A ~ W/V",
            safe="A fluid at rest, or one that moves slowly enough to stay near balance.",
            breaks="Fast change, or solids and thick fluids, where the push depends on direction.",
        )],
    ),
    _f(
        "GRADIENT",
        "spatial rate of change of a scalar quantity",
        ["length", "concentration", "temperature", "pressure", "chemical_potential"],
        ["slope"],
        note="decomposes only relative to the quantity being graded — name that quantity in the entry",
        equations=[_eq(
            "gradient and what it drives",
            "∇c; J = -(D c/RT) ∇μ",
            "∂c/∂t = -∇·J",
            [("c", "concentration", "mol/m^3"),
             ("L", "length over which c changes", "m"),
             ("J", "flux", "mol/(m^2*s)"),
             ("D", "diffusivity", "m^2/s"),
             ("μ", "chemical potential", "J/mol"),
             ("R", "gas constant", "J/(mol*K)"),
             ("T", "temperature", "K"),
             ("t", "time", "s")],
            "J ~ D*c/(R*T)*μ/L ~ c*L/t",
            safe="A smooth field, close to balance.",
            breaks="At a jump, such as a membrane, the slope is not defined. Use the difference across it.",
        )],
    ),
    _f(
        "DIFFUSION",
        "flux of a quantity down its own gradient",
        ["concentration", "diffusivity", "flux", "area", "time", "length"],
        ["dispersion"],
        equations=[_eq(
            "Fick's laws",
            "J = -D ∇c",
            "∂c/∂t = ∇·(D ∇c)",
            [("J", "flux", "mol/(m^2*s)"),
             ("D", "diffusivity", "m^2/s"),
             ("c", "concentration", "mol/m^3"),
             ("L", "length over which c changes", "m"),
             ("t", "time", "s")],
            "J ~ D*c/L ~ c*L/t",
            safe="Dilute, no flow, distances far above one molecular step.",
            breaks="Crowded or patchy media, where spreading is not in step with the square root of time.",
        )],
    ),
    _f(
        "THERMAL_EXCHANGE",
        "energy transfer driven by a temperature difference",
        ["temperature", "energy", "heat_capacity", "thermal_conductivity", "area", "time"],
        ["thermal", "heat"],
        equations=[_eq(
            "conduction between two bodies",
            "P = k A (T_h - T_c)/L",
            "C dT_c/dt = k A (T_h - T_c)/L",
            [("P", "heat flow", "W"),
             ("k", "thermal conductivity", "W/(m*K)"),
             ("A", "contact area", "m^2"),
             ("L", "thickness between them", "m"),
             ("T_h", "warm side temperature", "K"),
             ("T_c", "cool side temperature", "K"),
             ("C", "heat capacity of the cool side", "J/K"),
             ("t", "time", "s")],
            "P ~ k*A*T_h/L ~ C*T_c/t",
            safe="Steady k, and a cool side that stays even inside.",
            breaks="Radiation or moving air carrying most of the heat, or a thick body with its own inner slope.",
        )],
    ),
    _f(
        "FLOW",
        "bulk transport of mass and momentum through or around a body",
        ["mass", "velocity", "momentum", "density", "viscosity", "volume", "time"],
        ["current", "advection"],
        equations=[_eq(
            "carried mass and momentum",
            "ṁ = ρ v A",
            "ρ(∂v/∂t + (v·∇)v) = -∇p + μ∇²v + ρg, with ∇·v = 0",
            [("ṁ", "mass flow", "kg/s"),
             ("ρ", "density", "kg/m^3"),
             ("v", "velocity", "m/s"),
             ("A", "cross-section", "m^2"),
             ("p", "pressure", "Pa"),
             ("μ", "dynamic viscosity", "Pa*s"),
             ("g", "gravity", "m/s^2"),
             ("L", "length over which the flow changes", "m"),
             ("t", "time", "s")],
            "ρ*v/t ~ ρ*v*v/L ~ p/L ~ μ*v/L**2 ~ ρ*g ~ ṁ*v/(A*L)",
            safe="Constant density, viscosity that does not depend on shear.",
            breaks="Near the speed of sound, or blood, mud and other fluids that thin when sheared.",
        )],
    ),
    _f(
        "RESONANCE",
        "response of a driven system peaking near a natural frequency",
        ["frequency", "angular_frequency", "damping_coefficient", "mass", "elastic_modulus", "energy"],
        ["oscillation", "vibration"],
        equations=[_eq(
            "driven, damped oscillator",
            "A(ω) = F₀/√[(k - mω²)² + (cω)²]",
            "m d²x/dt² + c dx/dt + k x = F₀ cos(ωt)",
            [("A", "steady amplitude", "m"),
             ("F₀", "driving force", "N"),
             ("k", "stiffness", "N/m"),
             ("m", "mass", "kg"),
             ("ω", "driving angular frequency", "rad/s"),
             ("c", "damping", "kg/s"),
             ("x", "displacement", "m"),
             ("t", "time", "s")],
            "m*x/t**2 ~ c*x/t ~ k*x ~ F0 ~ A*k ~ A*m*ω**2",
            safe="Small motion, after the start-up has died away.",
            breaks="Large motion, where stiffness changes with x.",
        )],
    ),
    _f(
        "PHASE",
        "reorganization of state at a critical value of a control parameter",
        ["temperature", "pressure", "latent_heat", "entropy", "free_energy"],
        ["transition", "state_change"],
        equations=[_eq(
            "line between two phases",
            "dP/dT = L/(T Δv)",
            "dm/dt = P_heat/L",
            [("P", "pressure on the line", "Pa"),
             ("T", "temperature on the line", "K"),
             ("L", "latent heat", "J/kg"),
             ("Δv", "change in volume per mass", "m^3/kg"),
             ("m", "mass changed over", "kg"),
             ("P_heat", "heat flow in", "W"),
             ("t", "time", "s")],
            "P/T ~ L/(T*Δv) ~ P_heat*t/(m*T*Δv)",
            safe="Both phases present at balance, all the heat going into the change.",
            breaks="Changes with no latent heat, and supercooled or superheated states.",
        )],
    ),
    _f(
        "STRAIN",
        "deformation measured against a reference length",
        ["length", "displacement", "stress", "elastic_modulus", "energy", "surface_tension"],
        ["deformation", "stretch"],
        equations=[_eq(
            "strain and stress",
            "ε = ΔL/L₀; σ = E ε",
            "dε/dt = (1/E) dσ/dt + σ/η, where the material also creeps (Maxwell)",
            [("ε", "strain", "1"),
             ("ΔL", "change in length", "m"),
             ("L₀", "reference length", "m"),
             ("σ", "stress", "Pa"),
             ("E", "Young's modulus", "Pa"),
             ("η", "creep viscosity", "Pa*s"),
             ("t", "time", "s")],
            "ε ~ ΔL/L0 ~ σ/E ~ σ*t/η",
            safe="Small strain along one direction, below yield.",
            breaks="Large stretch, yield, or grained material whose stiffness depends on direction.",
        )],
    ),
]

FAMILIES: Dict[str, Family] = {f.id: f for f in SEED_FAMILIES}

_ALIASES: Dict[str, str] = {}


def _reindex() -> None:
    _ALIASES.clear()
    for fam in FAMILIES.values():
        _ALIASES[fam.id.lower()] = fam.id
        for a in fam.aliases:
            _ALIASES[a.lower()] = fam.id
        for part in fam.id.lower().split("_"):
            _ALIASES.setdefault(part, fam.id)


_reindex()


def register_family(family: Family, *, replace: bool = False) -> Family:
    """Add a family. The list is open — '+ yours' is part of the spec.

    Raises ValueError on a duplicate id unless ``replace=True``, and on a
    decomposition that does not reach named physical terms, because that is
    the falsifier and it is cheaper to enforce at the door.
    """
    if not replace and family.id in FAMILIES:
        raise ValueError(f"family already registered: {family.id}")
    findings = audit_family(family)
    if findings:
        raise ValueError("; ".join(findings))
    FAMILIES[family.id] = family
    _reindex()
    return family


def resolve(term: str) -> Optional[str]:
    """Map a loose term ('gravity', 'heat', 'STRAIN') to a family id."""
    if not term:
        return None
    key = str(term).strip().lower()
    if key in _ALIASES:
        return _ALIASES[key]
    return None


def audit_family(family: Family) -> List[str]:
    """The falsifier, applied to one family."""
    findings = []
    if not family.id or family.id != family.id.upper():
        findings.append(f"{family.id!r}: id must be uppercase")
    if not family.term:
        findings.append(f"{family.id}: no physical term stated")
    if not family.decomposition:
        findings.append(f"{family.id}: mis-filed — decomposes to nothing")
    findings.extend(validate_provenance(family.provenance, where=family.id or "family"))
    for token in family.decomposition:
        if token not in PHYSICAL_TERMS:
            findings.append(
                f"{family.id}: mis-filed — '{token}' is not a named physical term "
                f"(add it to PHYSICAL_TERMS or re-file the family)"
            )
    for eq in family.equations:
        findings.extend(f"{family.id}: {eq.get('name')}: {f}" for f in equation_findings(eq))
    return findings


def audit_families(families: Optional[Dict[str, Family]] = None) -> List[str]:
    """Run the falsifier over the whole list. Empty return = nothing mis-filed."""
    fams = FAMILIES if families is None else families
    findings: List[str] = []
    for fid in sorted(fams):
        findings.extend(audit_family(fams[fid]))
    return findings


def format_families(families: Optional[Dict[str, Family]] = None) -> str:
    fams = FAMILIES if families is None else families
    lines = []
    for fid in sorted(fams):
        fam = fams[fid]
        lines.append(f"  {fid}")
        lines.append(f"      term    {fam.term}")
        lines.append(f"      →       {', '.join(fam.decomposition)}")
        for eq in fam.equations:
            lines.extend(format_equation(eq, "      "))
        if fam.note:
            lines.append(f"      note    {fam.note}")
    return "\n".join(lines)


# ── selftest ──────────────────────────────────────────────────────

def selftest() -> List[str]:
    """Assertions this module must survive. Returns failures (empty = OK)."""
    fails = []
    if audit_families():
        fails.append("seed families do not survive their own falsifier")
    if resolve("gravity") != "GRAVITY_LOAD":
        fails.append("alias resolution broken for 'gravity'")
    if resolve("heat") != "THERMAL_EXCHANGE":
        fails.append("alias resolution broken for 'heat'")
    if resolve("nonsense_term") is not None:
        fails.append("resolve() invented a family")
    bad = Family("VIBES", "a feeling about a system", ("mood",), provenance=_SEED_PROVENANCE)
    if not any("mis-filed" in f for f in audit_family(bad)):
        fails.append("falsifier failed to catch a family with no physical decomposition")
    unmarked = Family("UNMARKED", "a term", ("length",))
    if not any("provenance" in f for f in audit_family(unmarked)):
        fails.append("a family with no provenance was accepted")
    if len(FAMILIES) < 9:
        fails.append("seed family list is short")
    return fails


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="T2 families — the physics base")
    ap.add_argument("--list", action="store_true", help="print the family list")
    ap.add_argument("--audit", action="store_true", help="run the falsifier")
    ap.add_argument("--term", help="resolve a loose term to a family id")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        fails = selftest()
        for f in fails:
            print(f"FAIL  {f}")
        print("families: OK" if not fails else f"families: {len(fails)} FAILED")
        return 1 if fails else 0

    if args.term:
        fid = resolve(args.term)
        if args.json:
            print(json.dumps({"query": args.term, "family": fid}, indent=2))
        elif fid:
            print(f"{args.term} → {fid}")
            print(format_families({fid: FAMILIES[fid]}))
        else:
            print(f"{args.term} → (no family; add one with register_family)")
        return 0 if fid else 1

    if args.audit:
        findings = audit_families()
        if args.json:
            print(json.dumps({"findings": findings, "clean": not findings}, indent=2))
        else:
            for f in findings:
                print(f"  MIS-FILED  {f}")
            print("families audit: CLEAN" if not findings else f"families audit: {len(findings)} finding(s)")
        return 1 if findings else 0

    if args.json:
        print(json.dumps({fid: FAMILIES[fid].to_dict() for fid in sorted(FAMILIES)}, indent=2))
    else:
        print(f"\n  FAMILIES ({len(FAMILIES)}) — one physical term each\n")
        print(format_families())
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
