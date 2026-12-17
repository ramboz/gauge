---
status: draft
---

# 018-03: shaper adapter

## Acceptance Criteria

1. For each `docs/releases/<slug>.md`, it returns:
   - `slug`;
   - `title`: the text after `# Release Plan: `;
   - `status`: the first backticked value under `## Status`, if it's one of
     `candidate|committed|shipping|shipped|dropped`, else `unknown` with a warning.
2. `## Appetite` and `## JIG Handoff` are returned as raw text, for display only. No
   number, date or spec id is extracted from them. A test feeds a plan whose appetite
   contains a date and checks that no field holds it.
3. A slug referenced by a spec's `release:` with no plan file gives the warning
   "spec NNN: release '<slug>' has no docs/releases/<slug>.md". It matches the spec
   008 case in `test/fixtures/pegboard/expected.json`.
4. A project with no `docs/releases/` returns no releases and no error.
