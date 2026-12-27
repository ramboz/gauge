---
status: done
tests: acceptance/test_026_02.py
---

# 026-02: Fix a repository that `gh` can't see being reported as empty

`gh pr list --search …` answers `[]` with exit code 0 also for a repository that the active login can't see, or that doesn't exist. The report then says "Nothing from hopper", and
`"github": true`. The same command without `--search` fails for such a repository, with the reason. [ADR-0026](../../decisions/adr-0026-an-empty-answer-is-asked-again.md)
allows that second call.

This replaces "asks once" in criterion 1 of [025-02](../025-gauge-report/slice-02-github.md). The rest of that slice stays.

## Acceptance Criteria

1. If the answer to the search is an empty list, gauge asks a second time: `gh pr list -R acme/shop --state all --limit 1 --json number`, without `--search`. As in the first call, `-R` is
   there only if `origin` is on github.com.
2. If the second call fails, GitHub counts as not answering, with the first line of that call's stderr as the reason. With a log the report is then made as it is today
   when the first call fails, and exits 0. For `GraphQL: Could not resolve to a Repository with the name 'acme/shop'. (repository)`:
   - `--json` has `"github": false`, and each slice `"state_from": "log"`.
   - The text says `(by the log alone)` at a slice with a pull request. Under "Not known" are `GitHub: GraphQL: Could not resolve to a Repository with the name 'acme/shop'. (repository)` and
     `what was merged or closed since hopper ended`, and no `GitHub doesn't show its pull request`.
3. If it fails and there is no log, gauge exits 2 with nothing on stdout, and stderr has `GitHub doesn't answer: ` with the same reason.
4. If the second call ends with exit code 0, all is as today, whatever it prints: without a log "Nothing from hopper.", `"github": true` and exit code 0; with one, `001-01: GitHub doesn't show its pull request`.
5. There is no second call if the first one fails, if its answer can't be read, or if the list has anything in it, also if that is only a pull request from a fork.
6. The second call can't ask the person anything, as the first can't: `GH_PROMPT_DISABLED` is `1` and stdin is empty. *For the reviewer, as no test can show it in short time:* it
   ends after 60 seconds as the first does, and then counts as failed.

## Where it ends

- gauge doesn't say which login is active or what to do about it. The reason is what `gh` says.
- If `gh` sees the repository but not its pull requests, that isn't noticed.

## For the builder

- It is a bug fix, so add a test to `test/test_report.py` that fails before it. The stand-in for `gh` there gives every call the same answer, so the test needs one that tells the two apart.
- No test of today has to change.
- The code is in `read_github` in `gauge/report.py`. `docs/architecture.md` says "with one call of `gh pr list`": add the second one there.

## Notes

- Both calls go through `_ask_gh` in `gauge/report.py`, so the second has the same environment, empty stdin and 60 seconds as the first.
