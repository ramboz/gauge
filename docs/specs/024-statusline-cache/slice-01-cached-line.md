---
status: ready
---

# 024-01: Cached line with a background refresh

## Acceptance Criteria

1. **Key:** the cache keeps one line per registered project and current branch, under
   `<user cache>/gauge/statusline/` (`$XDG_CACHE_HOME`, else `~/.cache`). The project and
   branch are found as in 022-01 AC 1 and AC 2.
2. **Fresh:** when the cached line for the key is under 15 minutes old, `gauge
   statusline` prints it and exits 0. It does not run `cost.py`, `jig` or `git log`.
3. **Stale:** when the line is 15 minutes old or more:
   - `gauge statusline` prints it with ` · <age>` appended, such as ` · 20m` or
     ` · 2h`;
   - it starts one background refresh for that key and exits 0 without waiting for it.
4. **Missing:** when there is no cached line yet:
   - `gauge statusline` prints `gauge · <owner/name> · …`;
   - it starts one background refresh and exits 0.
5. **Refresh:**
   - A refresh computes the line exactly as spec 022 does, and replaces the cached line
     atomically, so a reader never sees a partial file.
   - A refresh runs detached from the statusline process, so Claude Code cancelling
     the statusline does not stop it.
6. **One at a time:** while a refresh for a key is running, another stale or missing read
   of that key starts no second refresh. A refresh lock older than 10 minutes counts as
   abandoned and doesn't block one.
7. **Failure:** a refresh that fails keeps the previous cached line, and the line's age
   keeps growing. It writes nothing to stdout or stderr of any statusline run.
8. **Speed:** reading a fresh or stale line takes no subprocess other than one `git`
   call for the branch, and returns in under 0.5 s on the test fixtures.
9. **Unchanged:**
   - Outside a registered project, and on bad input, `gauge statusline` still prints
     nothing and exits 0, and writes no cache.
   - The line content from 022-01 is unchanged.
   - `gauge status` and `gauge spend` are unchanged.
