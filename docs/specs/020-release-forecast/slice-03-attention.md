---
status: draft
---

# 020-03: Attention queue

## Acceptance Criteria

1. The queue lists one entry per open release across all projects, ordered by tier,
   then by the tie-breaks in AC 2. **Tiers, highest first:**
   1. `at_risk`.
   2. Two cases:
      - `over-appetite`;
      - a servo run on one of the release's slices whose last `end` was `plateau` or
        `cap`.
   3. Three cases:
      - a slice whose newest `Jig-Review` is `fail`;
      - a dangling `release:` link;
      - hopper `claimed-elsewhere` passes in the last 7 days.
   4. Everything else.
2. Ties break by project id, then release slug. The same inputs always give the same
   order.
3. Each entry carries the reasons that placed it, as short phrases with their source:
   `forecast`, `servo`, `jig`, `hopper`, `shaper`. An entry with no reason sits in
   tier 4 with the reason `no signal`.
4. `stalled`, `advancing` and `unknown` don't move an entry above tier 4 by themselves.
5. The queue never rewrites, reorders or labels anything in a source repository. It is
   computed and printed only.
