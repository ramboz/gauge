---
status: ready
---

# Spec 025: `gauge report`, after an unattended night

## Why

hopper worked through the night. Now the owner opens a terminal in the project's folder and wants one command that answers: what was built, what waits for me
and where, what is stuck and why, what did it cost, and what isn't known. [ADR-0025](../../decisions/adr-0025-report-from-hoppers-log-and-github.md) says where the answers come from.

```text
gauge report [--since WHEN] [--json]
```

`WHEN` is `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM`, in local time.

## Words used here

- **The log:** `hopper/log.jsonl` in the repository's shared `.git` folder. hopper's `log.py` says what is in it.
- **Run:** a worker's try or a review. It has a `start` and an `end` line with the same `run`.
- **Cap:** the most that a run may cost. hopper counts it for a run whose cost isn't known.

## The state of a slice

| State | When | Under the heading |
|---|---|---|
| `merged` | its pull request is merged | Merged |
| `waiting` | ready for the owner to merge, or stopped at a decision | Waiting for you |
| `stuck` | all its tries failed | Stuck |
| `held_up` | hopper wrote why it couldn't go on, and will try again | Stuck |
| `open` | hopper isn't done with it, or was killed | Not finished |
| `closed` | its pull request was closed without merging | Closed without merging |

## Slices

| # | Slice | Depends on |
|---|---|---|
| 01 | [What the log says, and what it cost](slice-01-log-and-cost.md) | — |
| 02 | [What became of it on GitHub](slice-02-github.md) | 01 |

About 250 lines of Python in `gauge/report.py` were planned. It has 328 without empty ones, as a review found cases that the plan didn't have.

## Not in scope

- The next slice, why a ready one wasn't started, and the day's limit: `hopper status` has them.
- Several projects in one report, adding hopper's costs to `gauge spend`, forecasts, colours.
- The logs of other computers.

## What the owner decided

2026-12-25: the plan is approved, and the coordinator marks specs `ready` within it ("I don't want to have to approve every step until we
have a usable e2e demo working that I can test on my projects."). This spec was marked `ready` under that line.
