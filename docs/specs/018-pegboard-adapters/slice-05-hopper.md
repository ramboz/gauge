---
status: ready
---

# 018-05: hopper adapter

## Acceptance Criteria

1. It reads `.hopper/passes.jsonl`, one record per line, keeping the fields hopper
   001-03 defines:
   - time, slice id, servo verdict;
   - claim branch, command, exit code;
   - run id (AC 13).
   Field names follow hopper's final 001-03. Until that slice is `ready`, the names in
   `test/fixtures/pegboard/repo/.hopper/passes.jsonl` are used, and changing them is a
   one-place edit.
2. When a record has no run id field but its command contains `PEGBOARD_RUN_ID=<id>`,
   the id is taken from the command.
3. It lists remote claim branches with `git ls-remote --heads origin 'hopper/*'`. Each
   becomes `{slice, branch}`. With no remote, or when offline, the list is empty and a
   warning is given, not an error.
4. On the fixture it reports:
   - 2 passes;
   - 1 launched, with run id `a1b2c3d4e5f6`;
   - 1 `claimed-elsewhere`.
5. Bad JSON lines are skipped and counted in a warning. A missing file gives no passes.
