---
status: ready
---

# 019-01: Join and attribution precedence

## Acceptance Criteria

1. **Project:** set from the registry by the record's `cwd` when cost.py left it null,
   or when it gave a bare folder name. Otherwise it is kept.
2. **Run id:** a record whose session appears in a servo run's `session_ids` gets that
   `run_id`. If its slice evidence is weaker than `run`, it also gets the run's goal as
   its slice, with `item_source: run`.
3. **Claim branch:** a record with no run id whose git branch is `hopper/NNN-MM` gets
   slice `NNN-MM` with `item_source: branch`, if its evidence was weaker than `branch`.
4. **Evidence order:** stronger evidence is never overwritten:
   `tag > run > branch > trailer > file > request > none`.
5. **Spec and release:**
   - `spec` is the first three digits of `slice`.
   - `release` comes only from the jig adapter's `release` for that spec, else `null`.
   - No other path sets `release`.
6. **Activity:** a record in a hopper-launched run with `activity_source` `guess` or
   `none` becomes `implement` with `activity_source: run`. A tagged activity is kept.
7. On the fixtures, the join gives every session-level value in
   `test/fixtures/pegboard/expected.json` (project, release, spec, slice, item source,
   run id).
