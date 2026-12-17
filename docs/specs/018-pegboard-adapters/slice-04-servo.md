---
status: ready
---

# 018-04: servo adapter

## Acceptance Criteria

1. It reads the run ledger at `$SERVO_LEDGER`, else `<git common dir>/servo/ledger.jsonl`
   of the project. It never calls servo code. It never appends, so it never runs
   `reconcile`.
2. It folds `launch`, `observe` and `settle` entries into one record per `run_id`:
   - from `launch`: `goal`, `host`, `unit`, `reserved`;
   - from `observe`: `session_ids` (all of them), the highest `observed`, and the last
     non-`block` decision as `end`;
   - from `settle`: `settled`, or `null`.
3. On the fixture, run `a1b2c3d4e5f6` gives:
   - goal `007-02`;
   - session `c-run-0001`;
   - settled `1.2` `usd`;
   - end `pass`.
4. It reads the gate logs `.servo/runs/<session>.jsonl` (one `{turn, exit, composite,
   decision}` per line) into per-session turn counts and the last decision.
5. Bad JSON lines are skipped and counted in a warning. A missing ledger or runs folder
   gives no runs and no error.
