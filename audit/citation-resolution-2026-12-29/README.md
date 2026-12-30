# Citation resolution register — 2026-12-29 (sidecar, PROPOSED)

Full-file pass over `data/rosetta/entries.lid.jsonl` (225 entries, 539 `cited`
fields, 450 unique reference strings), requested after Indus's WO-SCITE3-PREP
return found five wrong references on lines 180–185 and said the file "needs its
own pass, not row patches".

**Nothing in `entries.lid.jsonl` was edited.** Findings sit beside the source
strings in `register.json`, the same way `registry/existence_leads.json` works in
JinnZ2/Living-Intelligence-Database. Files here:

- `SUMMARY.txt` — plain-text summary: counts, error clusters, what this does not establish
- `entries-lid-citations.tsv` — one row per unique reference string: state, DOI, title, venue, year, evidence URL, file lines, entry ids, the quoted source string, searches, note
- `register.json` — machine-readable register

States follow WO-SCITE: RESOLVED / AMBIGUOUS(n) / MISMATCH / NOT_FOUND (two
searches) / UNREACHABLE. Channels: Crossref, PubMed, arXiv. OpenAlex was not
used (shared daily budget), per the work order.

Counts (OBSERVED): RESOLVED 246, MISMATCH 29, AMBIGUOUS(2) 2, NOT_FOUND 173,
UNREACHABLE 0. All five Indus flags confirmed as MISMATCH with the same
replacement works Indus proposed.

Written by Perplexity (orchestrator model GLM 5.3). Base commit recorded in the
commit message.
