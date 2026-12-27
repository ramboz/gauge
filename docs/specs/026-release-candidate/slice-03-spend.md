---
status: done
tests: acceptance/test_026_03.py
---

# 026-03: `gauge spend` says that hopper's cost isn't in it

hopper's workers and servo's reviews leave no session log. So `gauge spend` doesn't have what they cost, and a person takes its total for everything. The amount is in hopper's log.

## Acceptance Criteria

1. For each project of the list that has a run in hopper's log, `gauge spend` adds one line to its warnings. They stand under "## Warnings", and in `warnings` of `--json`:

   ```text
   acme/shop: not counted here is what hopper's workers and reviews cost: $1.25. See `gauge report` in its folder
   ```

   Such lines come after the warnings of today, in the order of the list. They are the same for every `--by`.
2. The amount is written as `gauge report` writes it after "Cost: " when GitHub doesn't answer, from the same log:
   - a try for $1.00 and a review for $0.25 → `$1.25`
   - a try for $1.20 and one without a cost and with a cap of $1.50 → `at least $1.20 (1 without a known cost, for which hopper counts the cap of $1.50)`
   - only a try without a cost, with a cap of $1.50 → `not known (1 without a known cost, for which hopper counts the cap of $1.50)`
   - a try for $1.00, and one with a cap of $1.50 that still runs → `at least $1.00 (1 still running, for which hopper counts the cap of $1.50)`
   - a try for $1.00, and a line of the log that can't be read → `at least $1.00`
   - a try for $1.00, and a line of an unknown kind without a `cost`, a `run` or a `cap` → `$1.00`
3. With `--since 2026-03-02` only runs that started on that day or later count, in local time, as in `gauge report --since 2026-03-02`. If no run is left, there is no line, unless the log has a line that
   can't be read: then the amount is `not known`.
4. With `--project acme/shop` there is a line for that project only. With `--host copilot` or `--host codex` there is none, as hopper's workers run in Claude Code. With `--host claude` there is.
5. If the log is there and can't be opened, the line is `acme/shop: hopper's log can't be opened: Is a directory. What its workers and reviews cost isn't counted here`, with the system's reason.
6. All else stays:
   - No total, group, share or count has hopper's amount in it. `hosts` in `--json` is the same with and without a log.
   - Without a log, with an empty one, or with one that has no run and no line that can't be read, the output is the same as today, to the byte. So it is for a folder that isn't in a git repository or doesn't
     exist.
   - `gauge status` doesn't change. That is slice 04, so no test here checks it: *for the reviewer*.
7. Nothing in the project's folder or its `.git` changes, and `gh` isn't called.

## Where it ends

- A worker that never started (`void` in its `end`) isn't a run here, as it isn't a try in [025-01](../025-gauge-report/slice-01-log-and-cost.md). If the log has nothing else, there is no line. Beside other
  runs the amount is still that of `gauge report`.
- A `servo review` that a person starts is in no log, so it isn't in the amount.
- A line of an unknown kind counts as one that can't be read if it has a `cost`, a `run` or a `cap`, as in `gauge report`.
- A slice that another computer has claimed makes the amount "at least", as in `gauge report`, if this log has runs. Without any run there is no line.
- What `gauge report` learns from GitHub on top, such as a slice that only another computer knows, isn't in the line.

## For the builder

- `gauge/report.py` has all that reads and adds up the log (`read_log`, `read_slices`, `_costs`, `_amount`). Use it, so that the two can't differ.
- `docs/architecture.md` lists what each command reads: add hopper's log for `gauge spend`.
- `gauge status` calls `spend.collect` too, and may not change here.
- No test of today has to change.

## Notes

Choices where the slice is silent:

- If `cost.py` takes a `--since` that gauge can't read as `YYYY-MM-DD`, the amount is `not known`.
- If the only runs are workers that never started, and a line can't be read, the amount is `not known`, not `$0.00`.
