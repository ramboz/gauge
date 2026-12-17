---
status: draft
---

# 019-02: `gauge spend` rollup and output

## Acceptance Criteria

1. `gauge spend [--by DIMS] [--since YYYY-MM-DD] [--host H] [--project ID] [--json|--md]`.
   - `DIMS` is a comma list of `project, activity, release, spec, slice, host, model,
     agent, skill, session, month`. The default is `project,activity`.
   - An unknown dimension exits 2, naming it.
2. Amounts are summed per host and unit, never across units. Each host is its own
   section or object.
3. A null dimension value groups as `unattributed`. Every group shows its amount, share
   of the host total, call count and session count.
4. Each host section states:
   - the share of its amount resting on each `item_source`;
   - the share resting on each `activity_source`;
   - `not_yet_priced` sessions, as a count.
5. `--json` prints one object: `{"v": 1, "hosts": {...}, "warnings": [...]}`. Its shape is
   documented in the README. `--md` prints one table per host and the same shares and
   warnings as text. The default output is `--md`.
6. On the fixtures, `--by release,slice --json` gives:
   - claude `checkout-v2/007-02` 1.20 usd, `checkout-v2/007-01` 0.30 usd;
   - copilot `checkout-v2/007-01` 5.0 credits;
   - codex `unattributed/unattributed` 9000 tokens.
7. With no spend in range, it prints "no spend found" per host and exits 0. A failure in
   the cost.py runner exits 2 (018-06 AC 4).
