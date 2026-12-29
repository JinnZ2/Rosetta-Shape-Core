# SPDX-License-Identifier: CC0-1.0
"""Scope cards: where each shape holds, where it breaks, and what beats it.

Data: shapes/cards/cards.json. Template and rules: shapes/cards/SCOPE_CARD.md.
Each card also names its anchors: the quantity a claim hangs on, where that quantity
means something, and three zones. SAFE is where the claim holds, BREAKS is where it was
shown to fail, UNKNOWN is where to look next. SAFE is never a safety rating for a structure.
Status: PROPOSED. Stdlib only.

Usage:
    python -m rosetta_shape_core.shape_cards          # every card
    python -m rosetta_shape_core.shape_cards cube     # one card, with its sources
"""
from __future__ import annotations

import argparse
import json
from typing import List, Optional

from rosetta_shape_core._graph import ROOT

CARDS_PATH = ROOT / "shapes" / "cards" / "cards.json"
FIELDS = {"holds_where": "HOLDS WHERE", "breaks_where": "BREAKS WHERE",
          "leaves_unexplained": "LEAVES UNEXPLAINED", "if_constrained": "IF CONSTRAINED TO IT",
          "better_candidates": "BETTER SHAPE CANDIDATES"}
ZONES = ("safe", "breaks", "unknown")
MARKS = ("SOURCED", "DERIVED", "VOID")


def load() -> dict:
    return json.loads(CARDS_PATH.read_text(encoding="utf-8"))


def lines(card: dict):
    """Every marked line on a card, with where it stands."""
    for field in FIELDS:
        for line in card.get(field, []):
            yield field, line
    for i, a in enumerate(card.get("anchors", [])):
        for zone in ZONES:
            yield f"anchors[{i}].{zone}", a[zone]


def problems(data: dict) -> List[str]:
    """Lines that break the card rules: an empty field, an unknown mark, a claim without its source."""
    out = []
    for card in data["cards"]:
        for field in FIELDS:
            if not card.get(field):
                out.append(f"{card['id']}.{field}: empty; write a VOID line instead")
        for where, line in lines(card):
            if line["mark"] not in MARKS:
                out.append(f"{card['id']}.{where}: unknown mark {line['mark']}")
            if line["mark"] == "SOURCED" and not line["sources"]:
                out.append(f"{card['id']}.{where}: SOURCED with no source")
            if line["mark"] == "VOID" and line["sources"]:
                out.append(f"{card['id']}.{where}: VOID but names a source")
            out += [f"{card['id']}.{where}: source {s} is not listed"
                    for s in line["sources"] if s not in data["sources"]]
        if not card.get("anchors"):
            out.append(f"{card['id']}: no anchor")
        for i, a in enumerate(card.get("anchors", [])):
            for need in ("anchor", "meaningful_where", "not_meaningful_where", "next_experiment"):
                if not a.get(need):
                    out.append(f"{card['id']}.anchors[{i}]: no {need}")
            if a["unknown"]["mark"] != "VOID":
                out.append(f"{card['id']}.anchors[{i}]: the unknown zone holds an answer")
    return out


def main(argv: Optional[List[str]] = None) -> int:
    data = load()
    ap = argparse.ArgumentParser(description="Where each shape holds, breaks, and what beats it.")
    ap.add_argument("shape", nargs="?", choices=[c["id"] for c in data["cards"]])
    args = ap.parse_args(argv)
    for card in data["cards"]:
        if args.shape and card["id"] != args.shape:
            continue
        print(card["name"].upper())
        used = []
        for field, title in FIELDS.items():
            print(f"  {title}")
            for line in card[field]:
                used += line["sources"]
                names = f"  ({', '.join(line['sources'])})" if line["sources"] else ""
                print(f"    [{line['mark']}] {line['text']}{names}")
        for a in card["anchors"]:
            print(f"  ANCHOR  {a['anchor']}")
            print(f"    means something for: {a['meaningful_where']}")
            print(f"    means nothing for:   {a['not_meaningful_where']}")
            for zone in ZONES:
                used += a[zone]["sources"]
                names = f"  ({', '.join(a[zone]['sources'])})" if a[zone]["sources"] else ""
                print(f"    {zone.upper():<8}[{a[zone]['mark']}] {a[zone]['text']}{names}")
            print(f"    NEXT EXPERIMENT  {a['next_experiment']}")
        if args.shape:
            print("  SOURCES")
            for s in dict.fromkeys(used):
                src = data["sources"][s]
                print(f"    {s}: {src['citation']}  {src['opened']}{'  (' + src['note'] + ')' if src['note'] else ''}")
        print()
    print(data["zones_note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
