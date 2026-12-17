---
status: draft
---

# 017-01: Python skeleton replaces the Node runtime

## Acceptance Criteria

1. `python3 -m gauge --help` and `bin/gauge --help` exit 0 on Python 3.9 and 3.12 and
   name the `spend` and `status` commands. Both commands exit 2 with "not built yet"
   until their specs land.
2. `pyproject.toml` declares `requires-python = ">=3.9"` and no runtime dependencies.
   `pytest` passes and `ruff check` is clean.
3. These are gone from the tree: `src/`, `scripts/*.mjs`, `public/`, `test/*.test.mjs`,
   the Node-only fixtures, `package.json`, `gauge.config.example.json`, `oracle.sh` and
   `.servo/design-eval/`.
4. These stay byte-identical:
   - `test/fixtures/pegboard/`
   - `schemas/spend-record-v1.schema.json`
   - every closed ADR (0001–0018)
5. The `.gitignore` entries for Node and `.servo/design-eval` are removed. The secret
   ignores stay.
6. `README.md` says what gauge v1 is, in a few lines, and links the release plan and
   ADRs 0019–0023. It doesn't describe a server or a dashboard.
