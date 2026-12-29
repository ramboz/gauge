---
status: ready
---

# Spec 028: what servo's review remarked, in the report

## Why

servo's review can pass a pull request and still remark on something that isn't worth holding it up. With `"merge": "auto"` hopper merges by itself, and those remarks stay in a comment
that nobody reads. In a test with nobody present, three slices were merged that way with four different remarks. `gauge report` listed their tries and cost, and no remark.

The owner sees them in the report, and decides whether something is to be done.

## Where they are

servo starts its comment on the pull request with a record: `<!-- servo-review {"commit": …, "round": 1, "verdict": "pass", "blockers": [], "remarks": ["…"]} -->`. A remark has at most 500
characters, and there are at most five. servo needs no change.

`gh pr list` can give the comments in the call that gauge makes already, so [ADR-0025](../../decisions/adr-0025-report-from-hoppers-log-and-github.md) holds. For a list, `gh` gives only the
first 100 comments of a pull request.

Anybody can write a comment that looks like servo's. servo counts only those of the `owners` in `servo.json` on the target branch, and so does gauge. It takes that file from the clone, as
the owner's last fetch left it (`origin/<branch>`). hopper's own fetches go into a repository of its own, and don't count.

## Slices

1. [028-01](slice-01-remarks.md): `gauge report` shows the remarks under each merged slice.

## What it changes in spec 026

[026-05](../026-release-candidate/slice-05-other-checks.md) says that gauge asks GitHub "the same as today, to the letter", and which fields `--json` has. Now the call has two more fields and `--json` has one
more. All else in it holds. Its test, `acceptance/test_026_05.py`, allows these three from this plan on, with today's gauge too.

## What doesn't count

- Slices that aren't merged. The owner looks at those pull requests anyway.
- Remarks of earlier reviews, as they may be fixed.
- Blockers. If a pull request was merged after a failed review, only its remarks are shown.
- Doing something with a remark: no ticket, no new slice, and the next builder doesn't get it.

## Options rejected

- **hopper writes the remarks into its log.** Two repos would change, and a review that somebody starts by hand would still be missing.
- **A call of `gh` for each merged pull request.** It would get more than 100 comments, but a report would take a second longer for each slice.
