---
status: ready
---

# 024-02: Docs for the cached statusline

## Acceptance Criteria

1. The README's "Claude Code statusline" section says:
   - the line is served from a cache and refreshed in the background once it is
     15 minutes old;
   - an age suffix such as ` · 20m` marks a stale line;
   - `…` shows until the first refresh finishes;
   - the cache folder is `<user cache>/gauge/statusline/`.

   It no longer says the line is computed live.
2. In `docs/refinement-todo.md`, the "Statusline speed" item records:
   - the cached line is done (spec 024);
   - the measured refresh cost (12.5 s warm on the owner's Mac);
   - the remaining speed-ups, each with a trigger: a `cost.py` mode scoped to one
     project, reading only the current project's jig sources, and caching closed
     periods.
3. Spec 022's deviation log notes that 024 replaces 022-01 AC 7 for the statusline.
