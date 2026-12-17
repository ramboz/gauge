---
status: ready
---

# 017-02: jig v3 as a plugin; v2 scaffold retired

## Acceptance Criteria

1. `.claude/settings.json` declares the `jig-v3` marketplace pinned to the same tag as
   hopper's at the time, and enables `jig-v3@jig-v3`. Nothing from jig's plugin is
   copied into the repo.
2. `AGENTS.md` is the agent guide. It covers:
   - install steps for the plugin on Claude Code, Copilot CLI and Codex, as in hopper's
     `AGENTS.md`;
   - the jig v3 workflow;
   - the stack;
   - gauge's boundaries: read-only toward sources, no price table, unknown never zero.
   `CLAUDE.md` holds a single pointer to `AGENTS.md`.
3. These are gone:
   - `scaffold.json`, `docs/workflow.md`, `docs/memory/`;
   - the jig v2 markers in `.gitignore` (the ignore lines themselves stay);
   - v2-only boards and their instructions (`docs/specs/README.md`, the Hot Cache).
4. `jig lint docs/specs` exits 0. Old specs and slices with `deferred`, `abandoned`,
   `in_progress` or a missing status are mapped to a v3 status. A one-line note in each
   such file keeps the old value. No other text in them changes.
5. `docs/conventions.md` is rewritten for Python 3.9 stdlib, pytest, ruff and jig v3,
   keeping the rules that still apply:
   - never write to source repositories;
   - provenance and unknown states;
   - no secrets in logs or commits;
   - private portfolio data is sensitive.
   The commit says the owner approved the edit on 2026-12-17.
6. Closed ADRs 0001–0018 are unchanged.
