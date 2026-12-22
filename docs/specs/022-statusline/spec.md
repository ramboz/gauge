---
status: done
---

# 022: Release health in the Claude Code statusline

> Drafted 2026-12-21 from the owner's answers that day. Marked `ready` by the owner
> the same day.

## Problem

The owner wants a one-line gauge readout in Claude Code's statusline. This was deferred
from v1 in ADR-0021 and the release plan. Claude Code already shows the current
session's own cost, so gauge's line is about the release being worked on: its progress,
its forecast and RAG, and its spend so far (owner, 2026-12-21: "Release health").

Claude Code runs a statusline command again after each assistant message. A slow
command holds the line back, and a new message cancels a run that is still going
([docs](https://code.claude.com/docs/en/statusline.md)). The owner chose not to optimise
yet (2026-12-21). The line is computed live on every run, from a bounded window of
history, and speed work comes later as its own follow-up.

## In scope

- `gauge statusline`, a command that reads Claude Code's statusline JSON on stdin and
  prints one line.
- **The current release:** the release the current branch's slice belongs to; failing
  that, the project's only open release; failing that, a project-level line.
- **A bounded window:** history and spend are read from the release's start, capped at
  90 days back. Anything older is left out, and the line says so.
- Documentation of how to add the line to Claude Code's `settings.json`. A plugin cannot
  set a statusline, so the user adds it.

## Not in scope

- A cache, a background refresh or `refreshInterval`. The owner deferred speed work
  (2026-12-21), and the follow-up is recorded in `docs/refinement-todo.md`.
- Statuslines for Codex or Copilot.
- Writing to the user's `settings.json`. gauge only prints the snippet.
- Changing the default `--history-days` of `gauge status` (spec 020).

## Decisions

- **Window:** 90 days (owner, 2026-12-21). Older history is unlikely to reflect current
  velocity.

## Deviation log

- 2026-12-21, 022-01 AC 9: it said the existing tests pass untouched. But four checks
  pin `--help` to exactly `{spend,status}`, so any new command breaks them. With the
  owner's approval ("Update the checks"), they now list `statusline`, and AC 9 says so.
- 2026-12-22: spec 024 replaces 022-01 AC 7 ("writes no files") for the statusline.
  The line is now cached in `<user cache>/gauge/statusline/`, because the live line was
  too slow on a real machine. `gauge statusline --live` keeps 022's path.

## Slices

- [022-01: `gauge statusline` prints the current release's health](slice-01-statusline.md)
- [022-02: Set-up docs and skill note](slice-02-setup-docs.md)
