---
status: draft
---

# 018-02: jig v3 adapter

## Acceptance Criteria

1. When `jig status --json` is available (the `jig` command found via `$GAUGE_JIG`, else
   on `PATH`) and prints `"version": 1`, specs and slices are read from it.
   - Unknown keys are ignored.
   - Any other version makes the adapter fall back (AC 2) and record a warning.
2. Otherwise it reads `docs/specs/*/spec.md` and `slice-*.md` frontmatter directly:
   `status` lowercased, `release`. It gives the same records as AC 1 for
   `test/fixtures/pegboard/repo` (compared with `repo/jig-status.json`).
3. Each slice record carries:
   - `id` (`NNN-MM`), `spec` (`NNN`), `status`;
   - `release` (the spec's slug or `null`);
   - `done_at`: the commit time that first set `status: done`, from git, or `null`.
4. `Jig-Spec` and `Jig-Review` trailers are read from `git log` and returned as
   `commit -> slices`.
5. A spec whose `release:` slug isn't a safe slug (lowercase letters, digits, `-`) is
   recorded with `release: null` and a warning. It is never joined into a path.
6. A project with no `docs/specs/` returns no specs and no error. No file in the
   project changes (checked by `git status --porcelain` before and after).
