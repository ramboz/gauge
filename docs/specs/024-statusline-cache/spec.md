---
status: draft
---

# 024: A cached statusline line, refreshed in the background

> Drafted 2026-12-22 after the owner said yes to a cached line with a background refresh
> (2026-12-21). Only the owner marks it `ready`.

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

- **Stale after:** 5 minutes (this draft's assumption; see Open questions).
- **Cache folder:** `<user cache>/gauge/statusline/`, next to `cost-cache`. gauge
  writes only there and never to a source repository or host log. This replaces
  022-01 AC 7 ("writes no files") for the statusline.

## Open questions

- Is 5 minutes the right staleness? With the refresh taking about 12 s warm, a shorter
  time means more background `cost.py` runs.

## Slices

- [024-01: Cached line with a background refresh](slice-01-cached-line.md)
- [024-02: Docs for the cached statusline](slice-02-docs.md)
