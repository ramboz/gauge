---
status: ready
---

# Spec 026: gauge says plainly what it doesn't know

## Why

The first wave on the way to a release candidate. `gauge report` was right on a real run of hopper, but a few answers around it mislead:

- If `gh` can't see the repository, the report says "Nothing from hopper", as if there were nothing to do.
- `gauge spend`, `gauge status` and the statusline leave out what hopper's workers cost, and don't say so.
- A mistake in `--since` gets a message about the inside of the program, and "no log on this computer" is wrong when the log is in another clone.
- The report says "merge it" for a pull request on which another check than servo's two has failed or still runs.

An unknown value is never shown as zero or as healthy ([conventions](../../conventions.md)). These five slices make that true here.

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [Plain words for `--since` and for a missing log](slice-01-plain-words.md) | — |
| 02 | [Fix: a repository that `gh` can't see looks empty](slice-02-empty-answer.md) | — |
| 03 | [`gauge spend` says that hopper's cost isn't in it](slice-03-spend.md) | — |
| 04 | [`gauge status` and the statusline say it too](slice-04-status.md) | 03 |
| 05 | [Fix: a pull request with a failed check is reported as ready to merge](slice-05-other-checks.md) | — |

02 makes the second call of `gh` that [ADR-0026](../../decisions/adr-0026-an-empty-answer-is-asked-again.md) allows.

`hosts/` has copies of `gauge/` and `skills/`. After a change there, `python3 scripts/build_host_packages.py` writes them again, and the check `packages` compares them.

## Words used here

- **hopper's log:** `hopper/log.jsonl` in the repository's shared `.git` folder. All worktrees of a clone share it. Another clone has its own.
- **Run, cap:** as in [spec 025](../025-gauge-report/spec.md).
- **The list:** the list of projects, in `~/.config/gauge/config.json` or where `$GAUGE_CONFIG` points.

## Where it ends

| What | Example | What happens |
|---|---|---|
| Other ways to write a time | `--since 20260301`, `--since "last week"`, `--since 2026-03-01T18:30Z` | refused with the message of 01, on every version of Python |
| Days far away | `--since 0001-01-01`, `--since 9999-12-31` | works or gets the message of 01, whichever the computer's clock functions allow |
| An hour that the clocks skip or repeat | `--since 2026-03-29T02:30` in Berlin | taken as Python takes it |
| A quote or a control character in the value of `--since` | `--since "it's"` | the message shows it as Python writes such a text, on one line |
| `gauge spend --since` | `gauge spend --since yesterday` | as today: `cost.py` refuses it |
| Why `gh` can't see a repository | wrong login, renamed, deleted, no such name | not told apart. The report shows what `gh` says |
| `gh` sees the repository, but the search is late or incomplete | a pull request made a moment ago | as today: "GitHub doesn't show its pull request" |
| hopper's cost by day, model, activity or slice in `gauge spend` | `--by slice` | one line for each project, the same for every `--by`. `gauge report` has it by slice |
| hopper v0's own record | `.hopper/passes.jsonl` | as today. Only the lean hopper's log counts |
| A review that a person starts | `servo review 12` | in no log, so in no amount of gauge. README says so |
| Reasons not to merge that aren't checks | a conflict, a missing approval, a branch that is behind | not looked at by 05. GitHub shows them |
| Whether a check is required | an optional `lint` has failed | not told apart. 05 names it like any other |
| Two entries of the list with one `.git` | two folders of one repository | each gets its line, with the same amount |
| hopper's log in another clone or on another computer | the project was built in `~/tmp/shop`, the list has `~/code/shop` | not seen, and no line. README says so |

## Not in scope

The second wave, planned later:

- README for somebody who has never seen gauge: install, see the version, update and remove it, on all three hosts.
- What somebody with 1.0.0-beta.4 has to know.
- The release: a version that can be installed by its name, a release candidate instead of a beta, and what a release pull request may change.
- Tests on macOS in CI, and `jig-check` off for `main`.

Not planned: adding hopper's cost to the totals of `gauge spend` (ADR-0025 says that the two aren't added up), several projects in one report, which model made
which try, and new forecasts.

## Decisions it touches

- [ADR-0025](../../decisions/adr-0025-report-from-hoppers-log-and-github.md): one call of `gh`. [ADR-0026](../../decisions/adr-0026-an-empty-answer-is-asked-again.md), which the owner has accepted, replaces that
  point: a second one if the answer to the first is empty. That is 02. All else in ADR-0025 stays.
  05 reads more of the same answer: ADR-0025 names servo's two checks, and the other checks are in the field that gauge already asks for. gauge still judges nothing: it repeats GitHub's words.
- [ADR-0022](../../decisions/adr-0022-spend-record-and-attribution.md): amounts come from `cost.py`, and nothing is added up that has another source. Kept: 03 and 04 show hopper's
  amount in a sentence, never in a total.
- `gauge status` and the statusline are parked: they get nothing new. 04 is the one exception, as they now leave something out in silence. It adds words, no numbers of its own and no
  forecast. `AGENTS.md` names the exception.
- [Spec 025](../025-gauge-report/spec.md): 02 replaces "asks once" in criterion 1 of 025-02, and 01 changes the words in criterion 8 and 6 of it. Its tests that pin the old words are
  named in the slices. 05 adds to criterion 4 of 025-02, and changes the words for a slice that is ready by the log alone.

## What the owner decides by merging

- `gauge report --since` takes two forms only, a day or a minute, and refuses others that some versions of Python take today. Recommended: yes, as the README names only these two.
- `gauge status` and the statusline get a few words though they are parked. Recommended: yes. The other way is to take them out of the release candidate.
- The statusline gets `· without hopper` for good, once hopper has built something in that clone. Recommended: yes, as an amount without it is read as all.
- Any failed or running check keeps the report from saying "merge it", also one that isn't required. Recommended: yes, as GitHub's answer doesn't say which are required. The other way needs a
  second question to GitHub, for the branch rules.
- With 100 checks or more, the report never says "merge it", as `gh` gets no more than 100. Recommended: yes, as a failed one could be among the rest.
- Without an answer from GitHub, the report says "see on GitHub whether every check has passed, then merge it or close it". Recommended: yes, as the log knows only servo's two.
