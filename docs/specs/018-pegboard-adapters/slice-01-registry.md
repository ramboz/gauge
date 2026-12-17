---
status: ready
---

# 018-01: Project registry

## Acceptance Criteria

1. The registry is read from `$GAUGE_CONFIG`, else `~/.config/gauge/config.json`.
   - Format: `{"version": 1, "projects": [{"id": "owner/name", "path": "...", "deadline"?:
     "YYYY-MM-DD", "appetiteWindow"?: "YYYY-MM-DD"}]}`.
   - `~` in a path is expanded.
2. A missing registry exits 2. The message names both locations and shows a minimal
   example. It is not a traceback.
3. These are rejected with exit 2, naming the entry:
   - an `id` that isn't `owner/name`;
   - a duplicate `id` or path;
   - a date that isn't `YYYY-MM-DD`;
   - a `deadline` or `appetiteWindow` set to anything other than a date or the literal
     `unknown`.
4. `project_for(path)` returns the project whose folder contains the path, choosing the
   longest match. It returns `None` for a path outside every project. A worktree under a
   project's folder matches that project.
5. The registry is never written by gauge. A test shows its bytes are unchanged after a
   run.
