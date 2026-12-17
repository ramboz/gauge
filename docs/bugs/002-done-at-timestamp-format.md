---
status: done
---

# 002: `done_at` and trailer times depend on the git version

**Bug id:** `B-done-at-timestamp-format`

## Symptom

CI has been red since commit 61ec225 on `v1-poc`. On the GitHub runners,
`test/test_jig.py` reads `done_at` as `2026-11-05T10:00:00Z` where the tests expect
`2026-11-05T10:00:00+00:00`. Locally, git 2.43 prints the latter.

## Cause

`gauge/jig.py` passes `%cI` straight through. Newer git prints a UTC commit time with
`Z`, older git prints `+00:00`, and a commit made in another time zone keeps its own
offset. So the same commit reads differently by machine, and times from different zones
don't compare as strings, which the history and forecast work in spec 020 relies on.

## Expected

`done_at`, and a commit's `at` in `jig.trailers()`, are always UTC in the form
`YYYY-MM-DDTHH:MM:SSZ`, whatever the git version or the commit's time zone.
