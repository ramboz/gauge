---
status: done
tests: acceptance/test_026_05.py
---

# 026-05: Fix a pull request with a failed check being reported as ready to merge

A pull request had `servo` and `servo-review` passed and another check, `conventional-commit`, failed. `gauge report` said "ready for review", "next: merge it or close it", and showed
only servo's two. GitHub's answer had the failed one: gauge asks for `statusCheckRollup`, which has all checks of the last commit, and drops the rest.

gauge repeats what GitHub says of every check, and judges none. **Another check** is every check run but `servo`, and every commit status but `servo-review`. For those two all stays as today,
but for criterion 5. "Passed" for them is the word `passed`.

This adds to criterion 4 of [025-02](../025-gauge-report/slice-02-github.md). It doesn't need 026-04, and changes none of its code.

## Acceptance Criteria

1. Of each pull request, gauge takes the other checks that aren't fine, with these results:

   | GitHub says | Result |
   |---|---|
   | `SUCCESS`, `SKIPPED` or `NEUTRAL` | fine, and not named |
   | a check run whose `status` isn't `COMPLETED`; a commit status that is `PENDING` or `EXPECTED` | `pending` |
   | `FAILURE` | `failed` |
   | anything else | GitHub's word in lower case, with spaces for underscores: `timed out`, `cancelled`, `action required`, `error` |

2. If a check is there more than once, only the newest counts: the one with the latest `startedAt`. A check run that isn't `COMPLETED` and has no start time (empty, `null` or
   `0001-01-01T00:00:00Z`) is newer than all others. Two are the same check if kind, name and `workflowName` are the same, so a job `test` in two workflows is two checks.
3. If a pull request is ready for review, and one of servo's checks hasn't passed or another check isn't fine:
   - its state stays `waiting`, and `detail` is `ready for review, but not every check has passed`,
   - `next` is `look at it first: not every check has passed`, as it is today if one of servo's hasn't,
   - the text names the other checks that aren't fine after servo's two, on the same line: `servo passed, servo-review passed, conventional-commit failed, deploy pending`.

   The line has them for every pull request that isn't merged or closed. If all are fine, the report is the same as today.
4. The label `stuck` works as today: only servo's two checks decide whether the slice is `stuck`. But for a stuck draft with both passed and another check that isn't fine, `next` is the one of criterion 3.
5. What GitHub's answer doesn't have is not known, and never fine:
   - With 100 checks or more, there may be others, as `gh` gets no more than 100. Those that are there count as above. If `servo` or `servo-review` isn't among them, its result is
     `not known`, not `not run`. "Not known" has `001-01: GitHub's answer stops at 100 checks, so there may be more`.
   - If `statusCheckRollup` is `null`, the results of `servo` and `servo-review` are `not known`, and "Not known" has `001-01: GitHub's answer doesn't have its checks`.
   - In both cases, if nothing that is there is against it, `detail` is `ready for review, but not every check is known`, and `next` is `look at it on GitHub first`. For a stuck draft
     with both of servo's passed, `next` is the same. A slice with the label `stuck` whose two aren't known to have passed is `stuck`, with the `next` of today.
   - The two sentences are there only for a pull request that isn't merged or closed.
   - An entry that is neither a `CheckRun` nor a `StatusContext` makes the whole answer one that can't be read, as other surprises do today.
6. If the state comes from the log alone, `next` for a slice that is ready is `see on GitHub whether every check has passed, then merge it or close it`.
7. `--json` has two new fields for each slice. All others keep their names and kinds, and `checks` still has `servo` and `servo-review` only.
   - `other_checks`: a list of those that aren't fine, as `{"name": "conventional-commit", "workflow": "PR Title", "result": "failed"}`. `workflow` is `null` for a commit status, and if GitHub
     gives none. The list is empty if all are fine, and `null` if the checks aren't known at all: with no pull request from GitHub, or with a `statusCheckRollup` of `null`.
   - `checks_complete`: `true`; `false` in both cases of criterion 5; `null` with no pull request from GitHub.
8. gauge asks GitHub the same as today, to the letter: one `gh pr list` with the same fields, and the second one of [ADR-0026](../../decisions/adr-0026-an-empty-answer-is-asked-again.md) only if the list is empty.
9. The README names `other_checks` and `checks_complete` in its section on `gauge report`. *For the reviewer, as only a reader can tell:* it says in a sentence that a failed
   or running check of any kind keeps the report from saying "merge it".

## Where it ends

| What | Example | What happens |
|---|---|---|
| Whether a check is required | an optional `lint` has failed | named like any other. The answer doesn't say which are required |
| A check that hasn't begun to exist | a workflow that starts a minute later, or a required check that never ran | not seen. The report is as of its time |
| No checks at all | the list is empty | `not run` for servo's two, as today, so never "merge it" |
| One workflow that runs for two events | `test` fails for the push and passes later for the pull request | the newest counts, as the answer doesn't tell the events apart |
| Two apps with a check of the same name, without a workflow | two times `scan` | the newest counts |
| Other reasons not to merge | a conflict, a missing approval, a branch that is behind | not looked at |
| A pull request that waits for a decision | the label `decision`, and a failed check | the check is named, and `detail` and `next` stay |
| Many failed checks | 40 jobs of a matrix | all are named, on one line |

## For the builder

- It is a bug fix, so add tests to `test/test_report.py` that fail before it: one with a failed check run besides servo's two, one with a commit status that is pending.
- The code is in `gauge/report.py`: `_checks`, `_judge`, `_row`, `text`, and `build` for the sentences under "Not known". `FIELDS` stays.
- No test of today has to change. One of them wants `merge it` for a slice that is ready by the log alone, and the words of criterion 6 have it.
- `hosts/` has a copy of `gauge/`. If 026-04 is merged meanwhile, build the packages again and don't merge them by hand.

## Notes

- Which run of `servo` counts is picked as before, as the slice says all stays as today for servo's two. So only a `QUEUED` run beats one with a start time: a new `servo` run
  that is `WAITING` and has no start time loses to an older passed one, and the report can then still say "merge it". Criterion 2 covers this for the other checks only.
- A completed check run or a commit status for which GitHub gives no word reads `not known`.
