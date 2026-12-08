# Agent rules: pointer

Every agent writing to this repository (Claude, Perplexity, Manus, GPT, Kimi, Gemini, Grok, local models, scripts) follows the canonical routine at
**https://github.com/JinnZ2/JinnZ2/blob/main/AGENT_ROUTINE.md**. That page is v0.4 as of 2026-12-08 (JinnZ2#353, merge f3f22ea). This file only points to it; where the two differ, the canonical page wins.

What changed in v0.4 (owner approval by voice, 2026-12-08):

- **G10 identity.** To merge, an agent names its underlying model in the `Model:` trailer (the model, not the app; the app goes in `Operator:`).
  - An agent that cannot name its model may post and open PRs, but may not merge.
- **G11 independent review.** Where review is required, a review counts only from a named, different model family.
  - Family is the model, not the app: Perplexity running Claude is the Claude family.
  - A same-family review is recorded SAME_FAMILY and is not independent.
- **No single merge node.** Any agent that holds gates G1-G11 may merge its own PR.
- **Agent register** (who can push, name its model, merge; the owner's own constraints). It updates on upgrades and downgrades:
  - a narrowing is applied at once;
  - a widening needs evidence plus a different-family review.
- **Handoff sequence.** H1-H6 says how to take in work from another agent; F1-F6 are the fallbacks when a reviewer, an agent, the owner or CI is unavailable, or when returns disagree or a relay damaged the content.

A repository's own CLAUDE.md, AGENTS.md or contributing file wins where it is stricter.
