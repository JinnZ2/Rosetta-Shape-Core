# Number provenance register — 2026-12-01 (PROPOSED)

Part of a cross-repo pass marking numbers that may be pattern fills: values an AI produced from too little data, carried into the record as if measured or chosen for a reason. Requested by the originator (JinnZ2). Co-authored.

**Nothing else in this repo was edited.** Sidecar register only. Base commit: `0e6468227a03866c59ba807f3f85c8e1f846ecf7`.

Counts (OBSERVED, scanner output): {'UNSOURCED': 21}. Kind hints: {'CLAIM_VALUE': 21}.
Excluded as computed output (inside run/result paths, provenance = the generating code): 0 values in 0 files, listed in `register.json`.

## Classes
| Class | Meaning |
|---|---|
| `UNSOURCED` | Dimensionless score/weight/factor (0–1) with no source on its object chain |
| `LABEL_WITHOUT_SOURCE` | Label or key name claims measured/empirical/observed; no source |
| `SUM_MISMATCH` | Siblings that should close to 1 or 100 and don't |
| `FALSE_POSITIVE` | Flagged, cleared on reading, reason given |

`kind_hint`: `CLAIM_VALUE` (a number about the world: needs a source) or `DESIGN_OR_EXAMPLE` (config, rules, schema, example, scenario: needs a stated rationale, or the label ILLUSTRATIVE). Path-based hint, not a decision.

Signals: `PRECISION_EXCESS` (2+ decimals, no method), `REPEATED_VALUE xN files`.
`suspected_origin: PATTERN_FILL_SUSPECTED` = fits the fill signature; origin unresolved until sourced or voided.
Open slots per row stay VOID until filled: reference_condition, units, method, rationale, reviewer, review_outcome.

## Not covered
Numbers in prose, numbers in code constants, whether a value is correct (a sourced value can still be wrong). Scanner looks only at JSON values 0–1 under score-like keys.

## Efficiency scope (added 2026-12-01, PROPOSED)

`efficiency = useful_out / total_in` means something only with every part named. Two slots added to every row, VOID until filled:

- `boundary`: where `total_in` is counted from and to. What sits outside it (waste heat, restarts, landfill, upkeep) is unregistered by the number.
- `environment_window`: the conditions the number holds in (temperature, season, load, range) and that the environment must stay within for it to apply.

Signal `EFFICIENCY_SCOPE_MISSING`: the key names an efficiency and `boundary`, `environment_window`, `units` and the goal ("useful to whom") are not stated. This repo: 0 rows.
