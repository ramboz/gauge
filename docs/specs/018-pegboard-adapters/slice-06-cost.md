---
status: draft
---

# 018-06: Host spend through jig's cost.py

## Acceptance Criteria

1. cost.py is found, in this order:
   - `$GAUGE_COST_PY` (a path to a `cost.py` in a jig checkout);
   - else a copy fetched once from `ramboz/jig` at the commit pinned in `gauge/pins.py`
     into the user cache directory (never into a source repo).
   It is never copied into gauge's tree.
2. gauge runs it with its per-record JSON output, and with `--since`/`--host` passed
   through. Each record is checked against `schemas/spend-record-v1.schema.json`'s
   required fields and enums, using gauge's own small checker with no library.
   - Invalid records are dropped and counted in a warning.
3. Sessions cost.py reports as having no host total are returned as `not_yet_priced`,
   per host. They are never given an amount of 0.
4. If cost.py can't be found, fetched or run, or its output isn't the expected version,
   gauge exits 2. The message names the pin or path. It never reports zero spend.
5. On the fixture logs (with `CLAUDE_CONFIG_DIR`, `COPILOT_HOME` and `CODEX_HOME` set to
   `test/fixtures/pegboard/*`), the totals are:
   - claude 1.50 usd;
   - copilot 5.0 credits;
   - codex 9000 tokens;
   - `not_yet_priced` claude `[c-live-0003]`.
   Tests use a fake cost.py on `$GAUGE_COST_PY` that prints the fixture records. One
   test, skipped when no jig checkout is configured, runs the real one.
6. cost.py's task kinds are mapped to gauge's activities:
   - `spec`, `architecture`, `implement`, `review`, `research` stay as they are;
   - `debug`→`fix`;
   - `coordinate`→`dispatch`;
   - `docs`, `ship`, `compaction`→`other`;
   - any unknown kind→`other`, with the raw kind kept in `tags`.
   Its activity source `tag|agent|skill|guess` becomes `tag|subagent|skill|guess`.
