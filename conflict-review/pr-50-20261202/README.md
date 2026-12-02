# PR #50 conflict review — 2026-12-02

Status: CLAIM / DRAFT. Original: https://github.com/JinnZ2/Rosetta-Shape-Core/pull/50 . One concern: preserve and integrate that original PR against current default main without changing the original branch.

## Frozen sources

- Default main: `e9fb755251253524dc9715753339baadd60aeb87` — https://github.com/JinnZ2/Rosetta-Shape-Core/commit/e9fb755251253524dc9715753339baadd60aeb87
- Original PR head: `dd27f3c7d5fae73c317aa212b67b8fcf3f52bd72` (`claude/healing-folder-additions-u5aojl`) — https://github.com/JinnZ2/Rosetta-Shape-Core/commit/dd27f3c7d5fae73c317aa212b67b8fcf3f52bd72
- Merge base / original PR base: `7d60cce8a452a82a7a4ebb9d1f749b124c84001b` — https://github.com/JinnZ2/Rosetta-Shape-Core/commit/7d60cce8a452a82a7a4ebb9d1f749b124c84001b

OBSERVED: `git merge-tree --write-tree <main> <original-head>` returned exit 1, with only `README.md` in stages 1/2/3. Main added the top reading pointer and independent-audit-project block; original extended the existing glyph navigation line to the worked example, round-1/round-2 tests and scope-stamp test. `git diff <merge-base> <main>` changes 16 paths, while `git diff <merge-base> <original-head>` changes 40 paths. No original changed path has an identical blob on main (37 additions are absent, three modifications differ).

DERIVED: Not SUPERSEDED. Compatible README integration can keep main's additions and the complete original extended navigation statement; exact versions and both merge-base diffs will be retained here with hashes.

PROPOSED: Preserve original additions byte-for-byte where compatible; keep existing pinned/verbatim records unchanged. Preserve `.github/workflows/traffic.yml` only as an inactive named alternate because the work order prohibits creating a new workflow. No traffic API call, secret creation or workflow dispatch is authorized here.

OPEN: Traffic workflow activation and permission/secret decisions belong to the owner. Targeted checks, resync, preservation inventory and final paths are pending.

FALSIFIER: Missing source bytes, altered pinned inputs, discarded main/original statements, or failing targeted checks would invalidate the preservation/integration claim.

## Writer provenance

Agent: Manus
Model: unknown
Session: https://manus.im/app/7CHpscabHrc1asY69WMNwg
Based-on: e9fb755251253524dc9715753339baadd60aeb87
Scope: conflict-review/pr-50-20261202/; read: CLAUDE.md, READ_ME_THIS_WAY.md, METHOD_SPEC.md, SHAPE_SPEC.md, READING_PROTOCOL.md, README.md at all three source SHAs, original PR body/commits/files, both merge-base diffs, scoped preregistrations/READMEs, CI and pyproject.toml
Not-checked: whole-repository audit; external source accuracy; second-scorer agreement; live traffic API/token permissions; scientific validity; owner decisions; CI pending
