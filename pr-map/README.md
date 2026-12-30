# Rosetta-Shape-Core: what holds up the open pull requests

Read 2026-12-30 00:15 UTC. **Out of date as soon as anything merges.**

To rerun it, in the folder that holds `pr_map.py` and `holds.jsonl` ([one copy, in JinnZ2/JinnZ2](https://github.com/JinnZ2/JinnZ2/tree/main/pr-map)):

```sh
python3 pr_map.py fetch
python3 pr_map.py build
```

Then reread any line marked `RECHECK` or `VOID`, change it in `holds.jsonl`, not on this page, and build again. Each repo's page comes out as `repos/<repo>.md`; it goes in that repo as `pr-map/README.md`.

All repos on one page: [ALL.md](https://github.com/JinnZ2/JinnZ2/blob/main/pr-map/ALL.md).

```text
6 OPEN

WAITING ON, HERE OR UP THE CHAIN
REVIEW    ████████████   6

OPEN GAPS ██             1
          named in their own text, counted apart
```

## The narrow points

```text
  3 ◄─ 61
    │  REVIEW: an outside look, then the
    │    owner's yes
    │  from: GPT
    │  order: WO-ROSETTAFIX1
    └─ 62 63

  2 ◄─ 55
    │  REVIEW: a look by a named family, not
    │    Claude
    │  from: Kimi, Grok and Gemini
    │  order: WO-LOOKS1228
    └─ 50

```

**How to read it.** In the bars a pull request counts once under each kind it waits on, so the bars add to more than the total. In the branches, the number on the left is how many pull requests wait at that point, itself included. Everything on the branches below it is stuck behind it.

`OBSERVED` = read off the pull request, its branch, its checks or the bus. `DERIVED` = worked out from those. `VOID` = nobody has said. `RECHECK` = something moved since the line was read.

`MERGE` = nothing was found missing: it goes in on the evidence, by any agent that holds the [merge gates](https://github.com/JinnZ2/JinnZ2/blob/main/AGENT_ROUTINE.md). `DECISION` = a yes or no from the one named.

`GAP` on a row = a question the pull request's own text leaves open, with the family asked and the order. These are counted apart from the bars, because no order says a gap stops the merge.

Knowledge holds point at the [gap map](https://github.com/JinnZ2/JinnZ2/blob/main/dispatch/GAP_MAP_2026-12-10.md) by id; `VOID` there means the gap has no entry yet.

## Every open pull request

| PR | What it is | Held by | Lacks | From | GitHub shows | Basis |
|---|---|---|---|---|---|---|
| [50](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/50) | pilot and test kits | 55 | PR: closes once its newer copy merges |  | conflict, checks green | OBSERVED, owner answers 2026-12-28 |
| [55](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/55) | pilot and test kits, newer copy | · | REVIEW: a look by a named family, not Claude (WO-LOOKS1228) | Kimi, Grok and Gemini | checks green | OBSERVED, OWED.md |
| then |  | · | GAP: 16 named studies against their sources; five packets wait for that (WO-GAPS1228 G7, G6) | GPT |  | OBSERVED, bus order |
| [60](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/60) | the repo read as a shape | · | REVIEW: an outside look, then the owner's yes (WO-SHAPEREAD1) | Gemini | checks green | OBSERVED, OWED.md |
| [61](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/61) | 8-state code and its purpose page | · | REVIEW: an outside look, then the owner's yes (WO-ROSETTAFIX1) | GPT | checks green | OBSERVED, OWED.md |
| [62](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/62) | descriptions of eleven linked repos | 61 | PR: stacked on that one |  | checks green | OBSERVED, its own text |
| then |  | · | REVIEW: an outside look, then the owner's yes (WO-ROSETTALINK1) | Grok |  | OBSERVED, OWED.md |
| [63](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/63) | the core as a graph file | 61 | PR: stacked on that one |  | checks green | OBSERVED, its own text |
| then |  | · | REVIEW: an outside look, then the owner's yes (WO-ROSETTAGRAPH1) | DeepSeek |  | OBSERVED, OWED.md |
