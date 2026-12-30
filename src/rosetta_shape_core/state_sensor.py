# SPDX-License-Identifier: CC0-1.0
"""State sensor: emotion readings in, one of 8 octahedron faces out.

Three signs give eight combinations. An octahedron has eight faces, which are
the eight corners of the dual cube, so three signs name one face. Three axes and
eight states are one worked example; ``relation_shape`` has no fixed count.

    n = 1*(A < 0) + 2*(P < 0) + 4*(D < 0)      P, A, D: pleasure, arousal, dominance

SETTLED  the number, its bits, its corner, its 3 neighbours and its opposite
OPEN     whether the linked repos should read this face number, or go on reading
         the largest axis, as their code does today
VOID     a name for corner 2 (P- A+ D+), and any validation of the inputs

Status of ``read_mix`` and ``read_bridges``: PROPOSED. Full account, sources and
anchor points: docs/STATE_SENSOR.md. Stdlib only.

Usage:
    python -m rosetta_shape_core.state_sensor               # the 8 corners
    python -m rosetta_shape_core.state_sensor --bridges     # what the bridge records read now
    python -m rosetta_shape_core.state_sensor --read anger pressure
"""
from __future__ import annotations

import argparse
import json
import math
from typing import Dict, List, Optional, Sequence, Tuple

from rosetta_shape_core._graph import ROOT
from rosetta_shape_core._sensors import PAD_STATES

Vec = Tuple[float, float, float]
INPUTS_PATH = ROOT / "data" / "state_sensor" / "inputs.json"
BITS = (1, 2, 4)  # arousal, pleasure, dominance


def _check(n: int) -> None:
    if not 0 <= n <= 7:
        raise ValueError(f"state must be 0-7, got {n}")


def corner(n: int) -> Tuple[int, int, int]:
    """Signs (P, A, D) of state n, as in GEIS/octahedral_state.py with P=x, A=y, D=z."""
    _check(n)
    return (-1 if n & 2 else 1, -1 if n & 1 else 1, -1 if n & 4 else 1)


def number(p: float, a: float, d: float) -> Optional[int]:
    """State number for a reading, or None when an axis has no sign: zero, or not a finite number."""
    if any(v == 0 or not math.isfinite(v) for v in (p, a, d)):
        return None
    return (1 if a < 0 else 0) | (2 if p < 0 else 0) | (4 if d < 0 else 0)


def neighbours(n: int) -> List[int]:
    """The 3 states one sign change away."""
    _check(n)
    return sorted(n ^ b for b in BITS)


def opposite(n: int) -> int:
    """The state with all three signs changed."""
    _check(n)
    return 7 - n


def sign_label(n: int) -> str:
    return " ".join(f"{axis}{'+' if s > 0 else '-'}" for axis, s in zip("PAD", corner(n)))


def named_state(n: int) -> Optional[dict]:
    """The hand-labelled record whose signs name this corner, or None (VOID)."""
    _check(n)
    return next((s for s in PAD_STATES if s["corner"] == n), None)


def load_inputs() -> Dict[str, Vec]:
    data = json.loads(INPUTS_PATH.read_text(encoding="utf-8"))
    return {r["id"]: (r["P"], r["A"], r["D"]) for r in data["readings"]}


def read_mix(names: Sequence[str], activation: Optional[Dict[str, float]] = None,
             inputs: Optional[Dict[str, Vec]] = None) -> dict:
    """Read several emotions at once: activation-weighted mean, then its three signs.

    The mean follows ``EmotionSystem.pad_sum`` in Emotions-as-Sensors. A name with
    no stored values is listed under ``void`` and left out, never guessed.
    """
    inputs = load_inputs() if inputs is None else inputs
    activation = activation or {}
    used = [n for n in names if n in inputs]
    out = {"used": used, "void": [n for n in names if n not in inputs],
           "pad": None, "state": None, "thinnest": None,
           "conditions": None}  # the stored values were never given any (SYM002)
    if not used:
        return out
    mean = tuple(sum(inputs[n][i] * activation.get(n, 1.0) for n in used) / len(used)
                 for i in range(3))
    out["pad"] = tuple(round(v, 3) for v in mean)
    out["state"] = number(*mean)
    # The axis nearest zero is the sign most likely to change next.
    out["thinnest"] = "PAD"[min(range(3), key=lambda i: abs(mean[i]))]
    return out


def _records(node):
    if isinstance(node, dict):
        if isinstance(node.get("pad_co_activation"), list):
            yield node
        for v in node.values():
            yield from _records(v)
    elif isinstance(node, list):
        for v in node:
            yield from _records(v)


def read_bridges() -> List[dict]:
    """One reading per bridge record that lists the emotions it moves."""
    inputs = load_inputs()
    rows = []
    for path in sorted((ROOT / "bridges").glob("*.json")):
        for rec in _records(json.loads(path.read_text(encoding="utf-8"))):
            row = {"bridge": path.stem, "record": rec.get("id") or rec.get("name")}
            row.update(read_mix(rec["pad_co_activation"], inputs=inputs))
            rows.append(row)
    return rows


def table() -> List[dict]:
    inputs = load_inputs()
    rows = []
    for n in range(8):
        named = named_state(n)
        rows.append({
            "state": n, "bits": f"{n:03b}", "signs": sign_label(n),
            "one_step": neighbours(n), "opposite": opposite(n),
            "label_table": f"{named['state']} {named['label']}" if named else "VOID",
            "inputs": sorted(k for k, v in inputs.items() if number(*v) == n),
        })
    return rows


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Read emotion values as one of 8 octahedron faces.")
    ap.add_argument("--bridges", action="store_true", help="read every bridge record that lists emotions")
    ap.add_argument("--read", nargs="+", metavar="EMOTION")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.read:
        result = read_mix(args.read)
    elif args.bridges:
        result = read_bridges()
    else:
        result = table()
    if args.json:
        print(json.dumps(result, indent=2))
    elif args.read:
        n = result["state"]
        print("VOID: no reading" if n is None else f"state {n} ({n:03b})  {sign_label(n)}  mean {result['pad']}")
        print("conditions of the stored values: VOID")
        if result["void"]:
            print("no stored values:", ", ".join(result["void"]))
    elif args.bridges:
        for r in result:
            n = r["state"]
            print(f"{r['bridge']:<24} {r['record']:<24} {'VOID' if n is None else n}  "
                  f"{'' if n is None else sign_label(n)}  {' + '.join(r['used'])}")
    else:
        for r in result:
            print(f"{r['state']}  {r['bits']}  {r['signs']}  one step {r['one_step']}  opposite {r['opposite']}  "
                  f"inputs {len(r['inputs']):>2}  label {r['label_table']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
