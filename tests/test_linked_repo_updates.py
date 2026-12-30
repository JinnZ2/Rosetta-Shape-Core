"""Guards for docs/LINKED_REPO_UPDATES.md: old lines stay recorded, and do not come back as current."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Lines the linked repos' own code no longer supports, or never did.
WITHDRAWN = [
    "sum(agent_trust) = constant",
    "sum(all_agent_trust) = constant",
    "0.05 ≤ abs(lhs - rhs) / lhs < 0.10",
    "82-100% real efficiency",
    "The shadow IS consciousness",
    "φ-coupled systems may exceed it",
    "7-layer constraint pyramid",
    "Voice modes ARE binary states",
    "S_i = min(S_i, S_sat)",
]


def _files():
    yield from sorted((ROOT / "bridges").glob("*.json"))
    yield from sorted((ROOT / "atlas" / "remote").rglob("*.json"))


def _corrected():
    for path in _files():
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for row in data.get("local_corrections", []):
                if "reason" in row:
                    yield path, row


def test_withdrawn_lines_are_not_current():
    for path in _files():
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.pop("local_corrections", None)
        text = json.dumps(data, ensure_ascii=False)
        for line in WITHDRAWN:
            assert line not in text, f"{path.relative_to(ROOT)} states: {line}"


def test_every_correction_keeps_old_value_and_source():
    rows = list(_corrected())
    assert rows
    for path, row in rows:
        for key in ("date", "field", "old", "source", "status", "reason"):
            assert row.get(key), f"{path.name} {row.get('field')}: {key} missing"
        assert row["status"] in {"OBSERVED", "DERIVED", "PROPOSED", "VOID"}


def test_corrections_do_not_enter_the_bridge_index():
    from rosetta_shape_core import _bridges

    read_keys = set(_bridges._SHAPE_KEYS) | set(_bridges._FAMILY_KEYS) | set(_bridges._ENTITY_KEYS)
    for path, row in _corrected():
        assert not read_keys & set(row), path.name


def test_the_eleven_linked_sources_name_their_back_link():
    sources = json.loads((ROOT / ".fieldlink.json").read_text(encoding="utf-8"))["fieldlink"]["sources"]
    linked = [s for s in sources if "back_link" in s]
    assert len(linked) == 11
    for s in linked:
        assert s["back_link"]["file"] == "ROSETTA_LINK.md"
        assert s["back_link"]["pull_request"].startswith(s["repo"] + "/pull/")
