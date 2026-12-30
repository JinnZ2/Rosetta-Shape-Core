# Traffic workflow status — 2026-12-02

Status: OPEN / NOT ACTIVATED. This conflict-review draft preserves the original `traffic/README.md` and `scripts/traffic_pull.py` byte-for-byte from [original PR #50](https://github.com/JinnZ2/Rosetta-Shape-Core/pull/50) at `dd27f3c7d5fae73c317aa212b67b8fcf3f52bd72`.

The automatic/manual workflow instructions in the original README describe that original proposal, not an active workflow in this draft. The work order prohibits creating a new workflow. Consequently `.github/workflows/traffic.yml` is not added. Its exact original bytes are preserved at [`../conflict-review/pr-50-20261202/original-head/.github/workflows/traffic.yml.source`](../conflict-review/pr-50-20261202/original-head/.github/workflows/traffic.yml.source), with source SHA, Git blob SHA and SHA-256 in the review manifest. The `.source` suffix and location outside `.github/workflows/` make this inert evidence.

No secret was created or inspected, no traffic API request was run, no workflow was dispatched and no schedule was set up. The script's offline selftest passes 12/12 on Python 3.12.3. Live authentication, traffic permissions, history on real data and scheduled execution are not checked. Activation and token/permission decisions remain with the owner; this draft makes none of them.
