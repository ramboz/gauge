---
status: draft
---

# 023: Attribute servo's readiness judge spend to its run

> Drafted 2026-12-21 from [ADR-0024](../../decisions/adr-0024-servo-judge-cost-attribution.md),
> after the owner accepted its Option B1 that day ("Accept B1"). Only the owner moves it
> to `ready`.

## Problem

servo's `ready` skill pays for one `claude -p` judge call before it launches a run. That
call is saved as an ordinary Claude Code session, so gauge already counts it once
through `cost.py`. But it runs from a temporary folder. The record therefore has no
project and no run, and it falls into `unattributed`. servo's ledger knows which
project and goal the judge was for: it writes a `judge` entry and, after the call, a
`settle` entry. gauge's servo reader skips them, because a run starts only at a
`launch` entry. The entries also carry no session id to join on. ADR-0024 has servo
choose the judge's session id (`claude -p --session-id <uuid>`) and write it as
`session_id` on the `judge` entry.

## In scope

- Reading judge runs from servo's ledger, from `judge` entries and their `session_id`,
  apart from launch runs.
- Attributing the host log record of that session to the judge run's project, run id,
  activity and goal, under ADR-0022's evidence order.
- Saying in `gauge spend` how many judge calls in the window were attributed, how many
  have no host record, and how many have no session id to join on.

## Not in scope

- Any new source of spend. The ledger's `spent` and `reserved` amounts are never added
  to a report (ADR-0024).
- Matching by time window or by folder name (ADR-0024 Option B2, not accepted).
- Changing servo. Passing `--session-id` and writing it on the `judge` entry is servo's
  own work, done in its own repository.
- Judge runs in `gauge status`: run counts, stalled-run attention and forecasts keep
  using `launch` runs only.

## Open questions

- **servo's release.** This spec assumes the field is `session_id` on the `judge`
  entry, as ADR-0024 says. Confirm that against the servo release that ships it before
  this spec is `ready`, and have the fixtures copy that release's shape.

## Slices

- [023-01: Read judge runs and attribute their sessions](slice-01-judge-join.md)
- [023-02: Report judge calls that could not be attributed](slice-02-judge-report.md)
