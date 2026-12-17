---
status: ready
---

# 020-01: Release progress history from git

## Acceptance Criteria

1. For each release slug, progress at a time `t` is `done / total` over the slices of
   specs whose `release:` is that slug, at `t`. Slices with no status, or `draft`
   status, count in the total.
2. **Building the series:**
   - A release's series has one point per commit that changed a slice's `status:` or a
     spec's `release:` under `docs/specs/`.
   - It is built from `git log` with no checkout and no write.
   - The walk is limited to `--history-days` (default 120).
3. A test repository built in a temp folder, with scripted commits, gives the exact
   expected series. That includes a slice moved to another release, and a slice
   reopened from `done` to `ready`.
4. A release with no slices has the series `[]` and reads `unknown (no-slices)` later.
   A project that isn't a git repository has no series and gives a warning.
