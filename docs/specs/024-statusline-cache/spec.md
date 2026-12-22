---
status: ready
---

# 024: A cached statusline line, refreshed in the background

> Drafted 2026-12-22 after the owner said yes to a cached line with a background refresh
> (2026-12-21). Marked `ready` by the owner on 2026-12-22.

## Problem

Spec 022 computes `gauge statusline` live on every run. On the owner's Mac (five
registered repos, three hosts' logs), a run measured:
- 77 s with a cold cache;
- 12.5 s with `cost.py`'s parsed-log cache warm (#12, jig spec 155).

A warm run's time goes to:
- `cost.py` emitting about 215,000 records for every host and project: 9 s;
- `jig status` and git for every registered repo: about 3 s;
- gauge reading the records: about 2.5 s.

Claude Code reruns the statusline after each message and cancels a run that is still
going ([docs](https://code.claude.com/docs/en/statusline.md)). So at 12 s the line
rarely shows.

The owner chose to cache the line (2026-12-21). The statusline prints the last line it
saved at once, and starts a refresh in the background when that line is old. That makes
it fast however long the work takes. The speed-ups the profile suggests are left for
later; see Not in scope.

## In scope

- A cache of the computed line, kept per project and branch in gauge's user cache
  folder.
- Printing the cached line immediately, with its age once it is stale.
- Starting one background refresh, at most, when the line is stale or missing.
- What prints before the first line exists, and when a refresh fails.

## Not in scope

- Making the refresh itself faster. Options include a `cost.py` mode scoped to one
  project, reading only the current project's jig sources, and caching closed periods.
  They stay in `docs/refinement-todo.md`.
- Caching for `gauge status` or `gauge spend`.
- Claude Code's `refreshInterval`.
- Any change to the line's content or format from spec 022, apart from the age suffix.

## Decisions

- **Stale after:** 15 minutes (owner, 2026-12-22). A refresh costs about 12 s of
  `cost.py`, so a longer window means fewer background runs.
- **Cache folder:** `<user cache>/gauge/statusline/`, next to `cost-cache`. gauge
  writes only there and never to a source repository or host log. This replaces
  022-01 AC 7 ("writes no files") for the statusline.

## Deviation log

- 2026-12-22, 024-01 AC 3 and 024-02 AC 1: the age example ` · 7m` could never show,
  because a line only shows its age from 15 minutes on. With the owner's approval
  ("Change to 20m"), the example is now ` · 20m`.

## Slices

- [024-01: Cached line with a background refresh](slice-01-cached-line.md)
- [024-02: Docs for the cached statusline](slice-02-docs.md)
