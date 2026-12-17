---
status: draft
---

# 020-04: `gauge status` output

## Acceptance Criteria

1. `gauge status [--project ID] [--json|--md]` lists, for each registered project:
   - its releases, with slug, title, shaper status, progress (`done/total` and %),
     forecast, reason, RAG;
   - spend per host for that release (from 019);
   - the attention queue (020-03).
2. A project with no shaper plans shows:
   - its spec and slice counts;
   - its total spend;
   - `forecast: unknown (no-release-plan)`.
3. `--json` prints `{"v": 1, "projects": [...], "attention": [...], "warnings": [...]}`,
   documented in the README. `--md` prints one table of releases and one attention
   list. The default is `--md`.
4. Spend shown in `status` equals `gauge spend --by project,release` for the same range.
   A test checks this on the fixtures.
5. If spend can't be computed (018-06 AC 4), `status` still prints releases and
   forecasts, with spend shown as `unknown` and a warning. It exits 0.
