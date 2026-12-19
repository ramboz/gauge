---
status: done
---

# 003: An idle release reads as having no history

**Bug id:** `B-idle-release-history`

## Symptom

Found in the whole-branch review of v1. A release with 3 slices, 1 done, whose last
status change was 2026-03-10, with a registry `deadline: 2026-12-01`:
`gauge status --today 2026-12-18` prints `1/3 (33%) | unknown (no-slices) | gray`, and
attention puts it at tier 4 ("no signal"). With `--history-days 400` it correctly reads
`at_risk (deadline-passed)` and goes to tier 1.

## Cause

`gauge/history.py` loads each release's state at the start of the `--history-days`
window (the base commit) but never emits a point for it. So:

- a release with no change inside the window has the series `[]`, which `forecast()`
  reads as `no-slices`;
- a release with one change has a single point, which reads `insufficient-history`.

## Expected

The window's starting state is a point of each release's series. A release that existed
before the window and hasn't changed inside it also gets a closing point at "now" with
that same state, so the forecast sees an idle release as idle:

- `at_risk (deadline-passed)` or `at_risk (no-pace)` against a deadline;
- `stalled` with no target.

`no-slices` keeps meaning a release with no slices. A release created inside the window
still needs two real points; this bug doesn't change that.
