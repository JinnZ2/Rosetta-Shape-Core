# PR #50 conflict review — 2026-12-02

Status: RESOLUTION_DRAFT_WITH_OPEN_CHOICES / HOLD. New draft: https://github.com/JinnZ2/Rosetta-Shape-Core/pull/55 . Original: https://github.com/JinnZ2/Rosetta-Shape-Core/pull/50 . One concern: preserve and integrate that original PR against current default main without changing the original branch. This is finite conflict preservation, not a whole-repository audit or a new experiment.

## Frozen sources

| role | SHA | source |
|---|---|---|
| Current default main / replacement base | `e9fb755251253524dc9715753339baadd60aeb87` | https://github.com/JinnZ2/Rosetta-Shape-Core/commit/e9fb755251253524dc9715753339baadd60aeb87 |
| Original PR head (`claude/healing-folder-additions-u5aojl`) | `dd27f3c7d5fae73c317aa212b67b8fcf3f52bd72` | https://github.com/JinnZ2/Rosetta-Shape-Core/commit/dd27f3c7d5fae73c317aa212b67b8fcf3f52bd72 |
| Merge base / original PR's reported base | `7d60cce8a452a82a7a4ebb9d1f749b124c84001b` | https://github.com/JinnZ2/Rosetta-Shape-Core/commit/7d60cce8a452a82a7a4ebb9d1f749b124c84001b |
| First claim commit (draft opened immediately after its push) | `4fb8361016cd66c594ce2f49ba224ed3b2047d27` | https://github.com/JinnZ2/Rosetta-Shape-Core/commit/4fb8361016cd66c594ce2f49ba224ed3b2047d27 |
| Content preservation/integration commit | `6c51d3e25d0c591e40db967259734c397b3d192d` | https://github.com/JinnZ2/Rosetta-Shape-Core/commit/6c51d3e25d0c591e40db967259734c397b3d192d |

Authoritative reads were made with authenticated `gh`; source Git objects were fetched from GitHub into the assigned clone. `gh api repos/JinnZ2/Rosetta-Shape-Core/commits/main` confirms main at the SHA above. Main and original head were rechecked before the content commit; neither moved. No browser, login, global configuration or central-register edit was used.

## Actual conflict, not just GitHub's label

Commands, with the frozen SHAs above:

```text
git merge-base <main> <original-head>
git diff --binary <merge-base> <main>
git diff --binary <merge-base> <original-head>
git merge-tree --write-tree <main> <original-head>
```

The last command returned exit 1 and exactly one unmerged path, `README.md`; [merge-tree-evidence.txt](merge-tree-evidence.txt) contains the tree and stage entries. Complete differences are [main-since-merge-base.diff](main-since-merge-base.diff) and [original-since-merge-base.diff](original-since-merge-base.diff). Path lists are alongside them. Main changes 16 paths; original changes 40 paths (37 additions, 3 modifications). `README.md` is the only intersection and the only conflict.

| actual conflicting path | merge-base → main | merge-base → original head | disposition |
|---|---|---|---|
| `README.md` | Adds top-level reading-protocol pointer and two-line guidance; appends independent-audit-project section, preserving the existing glyph line. Reading pointer is carried by `2b4844a379b1469f613d112b7b09ae49db9cee3c`; audit section by `80ef60889fc2ead3370c5a2cd9b22fe7f07deac3`. | Extends the existing glyph navigation statement to `GLYPH_METHOD_EXAMPLES.md`, round-1 and round-2 bin-landing areas, and `tests_scope_stamp/`. | Entire main README kept byte-for-byte as a prefix. Appends a dated preservation note and the complete original extended navigation line, unchanged. No earlier statement replaced or consolidated. |

Exact conflict versions are [merge-base/README.md.source](merge-base/README.md.source), [main/README.md.source](main/README.md.source) and [original-head/README.md.source](original-head/README.md.source). SHA-256 values respectively: `16b478ca84d7842e20abfa784f22ebf63c29b00ab7c0e953d64731f85bd58fc0`, `c696e48481aaea46f6102f0fbe0aa90ed81e1c5f39681d0f94cbe8d374a7d2e1`, `d88f4306155fdc3962a484932ff2b05e993f08e5434873fc9a40fadb7aa73538`. Stage Git blob SHAs are `aa5fbc7b0753a499777e4d4a7a49ff64199aca44`, `605fbdabbac4977d68be41e3336152e0cb08e03e`, `e037b48790d7ac6138d9543c63e9423cd26cecb1`.

## Not superseded; preservation inventory

None of the 40 original changed paths has the same blob on main. All 37 original additions are absent; `README.md`, `tests_bin_landing/README.md` and `tests_bin_landing/score.py` differ. The latter two main versions equal their merge-base versions: main has not carried the parser amendment or pilot status. Complete carrying commit: VOID. TAF #88's clone-refspec note is not part of this PR (no CLAUDE.md change); that separate unit was not processed here.

[source-manifest.json](source-manifest.json) records every original changed path at merge base, main and original head, including explicit VOID absences, full source URLs, frozen commit SHA, Git blob SHA, byte count and SHA-256. There are 46 exact existing versions: original head's 40 files plus base/main's three pre-existing modified paths each. `.source` marks inert evidence, not executables or workflows.

- 38 paths are byte-for-byte canonical original-head copies: the new examples, parser amendment, pilot answers/results/blind sheets, test additions, round-2 and scope-stamp materials, traffic script and original traffic README. The parser and test README were unpinned existing files unchanged on main since the merge base; their previous versions remain archived beside the original-head versions.
- `README.md` is append-only integration described above, preserving both complete contributions.
- `.github/workflows/traffic.yml` is ONLY an inactive alternate: [original-head/.github/workflows/traffic.yml.source](original-head/.github/workflows/traffic.yml.source). No active workflow is added, altered or dispatched. [traffic/WORKFLOW_STATUS.md](../../traffic/WORKFLOW_STATUS.md) explains that the original README's workflow directions describe a proposal, not active automation in this draft.
- All 15 non-README main-side changed paths remain byte-identical to frozen main. Existing pinned method, preregistrations, stimuli, all existing round-1 live/retired packets, rules, specs and LICENSE remain unchanged. Original records, source boundaries and failed-parser alternatives remain available. No new entity IDs were allocated; eight inherited new packet codes had zero hits on current main.

## Local and preflight checks

Python 3.12.3; task-local pytest 9.2.0 and ruff 0.17.6. Existing repo preflight is absent, so the required supplied fallback was used against this clone.

| command/check | observed result |
|---|---|
| `python3 tests_bin_landing/score.py --selftest` | 75/75 PASS |
| `python3 tests_bin_landing_r2/score_r2.py --selftest` | 67/67 PASS |
| `python3 tests_scope_stamp/score_scope.py --selftest` | 32/32 PASS |
| `python3 scripts/traffic_pull.py --selftest` | 12/12 PASS, offline only |
| `pytest tests/test_bin_landing.py tests/test_bin_landing_r2.py tests/test_scope_stamp.py -q` | 11 passed; pin and packet regeneration checks included |
| `ruff check tests/test_bin_landing_r2.py tests/test_scope_stamp.py` | PASS |
| Read-only pilot `score(..., write=False)` | 216 answers, 0 missing; saved `results.json` and rows reproduce exactly; existing output files not regenerated |
| Archive/canonical/main/pinned/rules/no-marker invariants | 232/232 PASS |
| `git diff --cached --check -- README.md traffic/WORKFLOW_STATUS.md` | PASS for newly authored canonical prose |
| `python3 /home/ubuntu/wo_2026_12_02/register_repo/tools/agent_preflight.py . --base main` | PASS, exit 0; G3 notes intentional overlap with original #50 and its fetched refs |

Remote CI is **UNVERIFIED**, not green: at the integration head, `gh` reports zero check runs, zero status contexts and no Actions runs on this new branch, despite an existing CI workflow on main. The original head's 2026-11-02 CI has three successful jobs; those historical checks do not verify this new head. Final live check state is recorded in the draft PR body and assigned report rather than inferred from this document's snapshot. No workflow was added or dispatched to fill that gap.

## Reasoning / exact HOLD reasons

**OBSERVED:** One actual README conflict; 40 original changed paths not fully carried on main; all source bytes retained with hashes; compatible canonical files and targeted checks as above. Original #50 remains open and unchanged. Intentional overlap is with #50; no other original open PR was present in the initial scoped inventory.

**DERIVED:** Git-level preservation and tested parser/packet compatibility are achieved. This does not establish scientific validity, citation accuracy, agreement of human/model scorers, or live traffic behavior.

**PROPOSED:** Owner review of this draft as the replacement preservation branch. Retain main and original statements together rather than treating one side as a superseding judgment. No merge recommendation is made here.

**OPEN:** HOLD (1) owner choice to activate, omit or separately route the original traffic workflow: exact alternative retained; activation forbidden in this task; token/permission claims remain unverified. HOLD (2) new-head remote CI has no reported checks/runs, so CI cannot be claimed successful. Original experiment limits remain: kappa not run, round-2/scope answers absent, CARRIED source citations unverified, known C03 prefix-matching control unchanged. These are retained limitations, not silently repaired specimens.

**FALSIFIER:** An archive/source hash mismatch, discarded main/original statement, changed existing pin/verbatim boundary, packet-ID collision, or failing targeted check would refute the preservation/compatibility claim. Remote CI failure would prevent calling this draft CI-verified; an absent check is not a pass.

## Writer provenance

```text
Agent: Manus
Model: unknown
Session: https://manus.im/app/7CHpscabHrc1asY69WMNwg
Based-on: e9fb755251253524dc9715753339baadd60aeb87
Scope: original PR #50 paths except active workflow; README.md append-only; traffic/WORKFLOW_STATUS.md; conflict-review/pr-50-20261202/; read: repository rules/specs, three source revisions, both diffs, original PR metadata and scoped code/preregistrations/READMEs, CI and pyproject.toml
Not-checked: whole-repository audit/full unrelated suite; Python 3.9/3.11 locally; external citations; second-scorer agreement; live traffic API/token permissions; scientific validity; owner choices; new-head remote CI unverified
Relayed-from: Claude source files and DeepSeek answers as recorded in original PR #50 at its frozen head via gh/git; main/base source snapshots preserved verbatim. No new co-author or model identity is asserted.
```
