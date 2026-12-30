# SPDX-License-Identifier: CC0-1.0
"""Equations as symbols: a relation that depends on its environment, not a fixed value.

A stored number is a snapshot. ``frozen`` hands it over only for the conditions it
was taken in. It raises ``ScopeMismatchError`` when a condition differs, is not given,
or was never recorded with the number, and when nobody wrote any conditions down. A symbol with no family or principle yet is UNPLACED, never
forced into one. Pattern: supply_web/gaps.py in thermodynamic-accountability-framework.

Data: data/state_sensor/symbols.json. Convention: docs/STATE_SENSOR.md section 3.
Status: PROPOSED. Stdlib only.

Usage:
    python -m rosetta_shape_core.symbols              # every symbol
    python -m rosetta_shape_core.symbols --unplaced   # those with no family or principle yet
"""
from __future__ import annotations

import argparse
import json
from typing import Dict, List, Optional

from rosetta_shape_core._graph import ROOT

SYMBOLS_PATH = ROOT / "data" / "state_sensor" / "symbols.json"
UNPLACED = "UNPLACED"


class ScopeMismatchError(ValueError):
    """A snapshot was asked for outside the conditions it was taken in."""


def load() -> Dict[str, dict]:
    return {s["id"]: s for s in json.loads(SYMBOLS_PATH.read_text(encoding="utf-8"))["symbols"]}


def frozen(symbol: dict, environment: Optional[dict] = None):
    """The stored number, if ``environment`` states exactly the recorded conditions.

    A condition nobody recorded is refused too: how it stood when the number was
    taken is not known. Units are the ones in the condition's own name or in the source.
    """
    snap = symbol["frozen"]
    if snap is None:
        raise ScopeMismatchError(f"{symbol['id']} {symbol['symbol']}: no stored value, it is a relation")
    if snap["scope"] is None:
        raise ScopeMismatchError(f"{symbol['id']} {symbol['symbol']}: conditions never recorded (VOID)")
    given = environment or {}
    off = [f"{k}={given.get(k, 'not given')}, taken at {v}" for k, v in snap["scope"].items() if given.get(k) != v]
    off += [f"{k}={given[k]}, not recorded with the number" for k in given if k not in snap["scope"]]
    if off:
        raise ScopeMismatchError(f"{symbol['id']} {symbol['symbol']}: " + "; ".join(off))
    return snap["value"]


def unplaced() -> List[dict]:
    return [s for s in load().values() if s["place"] == UNPLACED]


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Equations as symbols that depend on their environment.")
    ap.add_argument("--unplaced", action="store_true")
    args = ap.parse_args(argv)
    for s in (unplaced() if args.unplaced else load().values()):
        place = s["place"] if s["place"] == UNPLACED else " ".join(s["place"])
        print(f"{s['id']}  {s['symbol']}  {s['name']}  [{place}]")
        print(f"        rate: {s['rate_form'] or 'VOID'}")
        print(f"        depends on: {'; '.join(v['name'] for v in s['environment'])}")
        if s["frozen"]:
            print(f"        snapshot conditions: {s['frozen']['scope'] or 'VOID'}")
        z = s["zones"]
        print(f"        anchor: {z['anchor']}")
        for zone in ("safe", "breaks", "unknown"):
            print(f"          {zone}: {z[zone] or 'VOID'}")
        print(f"          next experiment: {z['next_experiment']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
