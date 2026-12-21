---
status: draft
---

# 023-01: Read judge runs and attribute their sessions

## Acceptance Criteria

1. **Judge runs:** `servo.read` returns judge runs under their own key, apart from
   `runs`. Each ledger entry `{"kind": "judge", "run_id", "session_id", ...}` gives one,
   with its `at`, `goal`, `host`, `unit` and `session_id`. A later `settle` of the same
   run gives its `spent`. That figure is used only to tell that the host never started
   (`spent: 0`, see 023-02).
2. **Launch runs are unchanged:**
   - `fold()`'s launch runs and their fields are the same as before, on a ledger that
     mixes launch and judge entries.
   - A judge run never appears among them, so `gauge status` run lists, stalled-run
     attention and hopper joins don't see it.
3. **Join:** a spend record whose session belongs to a judge run gets:
   - `run_id`: the judge's run id;
   - `project`: the project whose ledger holds the run, but only when the record's
     project is null after the registry lookup. A project from cost.py or the registry
     is kept. When `$SERVO_LEDGER` is set, every project reads the same ledger, so no
     project is set this way;
   - `activity: evaluate` and `activity_source: run`, only when its activity source was
     `guess` or `none`;
   - when the goal is a slice id (`NNN-MM`): that slice, with `item_source: run`, only
     when its evidence was weaker than `run`. Then `spec` and `release` follow as in
     019-01 AC 5.
4. **Not yet priced:** an unpriced session of a judge run is counted under that
   project, as unpriced sessions of the registry's projects are.
5. **Amounts are untouched:** the record's `amount` and `unit` are kept as cost.py gave
   them. No judge or `settle` amount, nor `reserved`, is ever added to a record or a
   total.
6. **Unit check:** a judge run whose ledger `host` is not `claude` or whose `unit` is not
   `usd` attributes nothing, and adds one warning that names the run id.
7. **No session id:** a judge run with no `session_id` (a ledger written before servo
   recorded it) attributes nothing. Its session's records stay `unattributed`. Two judge
   runs that name the same session attribute nothing, and add one warning.
8. **Bad lines:** a judge entry with no string `run_id`, or with a `session_id` that is
   not a non-empty string, is skipped without a traceback, as other ledger entries are.
9. **Fixtures:** the synthetic pegboard fixtures gain one judge run with a session id,
   one without, and the matching Claude records in a temporary folder.
   `test/fixtures/pegboard/expected.json` gives their project, run id, activity and
   slice. No real path, prompt or amount is used.
