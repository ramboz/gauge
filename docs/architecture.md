> Status: Active, for gauge v1 (specs 017–021). Decisions:
> [ADR-0019](decisions/adr-0019-pegboard-spend-and-release-lens.md) to
> [ADR-0023](decisions/adr-0023-jig-v3-plugin-and-sibling-tooling.md). The Node
> dashboard this file used to describe was removed by slice 017-01; it remains in
> `main`'s history.

# Architecture: gauge v1

## Shape

gauge is a command-line tool. Each run reads its sources, joins them in memory, and
prints a report. It keeps no state: host logs and git history already hold everything it
needs.

```
host session logs ─┐
  (Claude, Copilot,│  jig cost.py --records (pinned commit) ─┐
   Codex)          ┘                                          │
jig v3 specs/slices, release:, trailers ─────────────────────┤
shaper docs/releases/<slug>.md ───────────────────────────────┤──▶ join ──▶ gauge spend  ─┐
servo ledger + .servo/runs/*.jsonl ───────────────────────────┤        └──▶ gauge status ─┤──▶ --json / --md
hopper .hopper/passes.jsonl + hopper/* branches ──────────────┤                           │
registry (~/.config/gauge/config.json or $GAUGE_CONFIG) ──────┘          gauge skill per host (the UI)
```

## Modules (package `gauge/`)

| Module | Role | Spec |
|---|---|---|
| `cli.py` | Arguments, exit codes (2 = can't report), output format | 017-01, 019, 020 |
| `registry.py` | Projects, their folders and curated targets; `project_for(path)` | 018-01 |
| `jig.py` | Specs and slices (`jig status --json`, else frontmatter), `release:`, `done_at`, trailers | 018-02 |
| shaper adapter | Release title and status; appetite text shown, never parsed | 018-03 |
| servo adapter | Run ledger folded per `run_id`; gate logs | 018-04 |
| hopper adapter | Pass records; claim branches | 018-05 |
| cost runner | Runs jig's `cost.py --records` at a pinned commit; validates records against spend-record v1 | 018-06 |
| join and rollup | Attribution precedence; per-host rollups with source shares | 019 |
| history, forecast and attention | Release progress from git; forecast tiers and RAG; attention queue | 020 |

Every adapter is a plain function from files or a command to dicts. There is no plugin
system, and no cache of results unless a measured run turns out too slow. Two things are
cached, both in gauge's user cache folder:

- jig's pinned `cost.py`, checked against its SHA-256;
- each session log as `cost.py` parsed it (`cost.py --cache`, jig spec 155), because
  reading every log took minutes (bug 005). `cost.py` decides when an entry still holds,
  and gauge's output is the same with or without it.

## Join keys

| Key | Produced by | Joins |
|---|---|---|
| slice id `NNN-MM` | jig, hopper, servo `goal`, `jig tag item=` | spend → slice → spec |
| spec `NNN` → `release:` slug | jig | spec → shaper release |
| session id | host logs, servo ledger `observe` | spend → servo run |
| `PEGBOARD_RUN_ID` | servo `ready launch`; hopper pass record | run → slice |
| branch `hopper/NNN-MM` | hopper claim; host logs' git branch | session → slice |
| `Jig-Spec` trailer | commits | commit → slices |
| folder (`cwd`) | host logs | session → project (registry) |

Attribution precedence, strongest first (ADR-0022): `jig tag item=`, then run id, then
claim branch, then `Jig-Spec` trailer, then a spec or slice file touched, then the
request text, then none. Release is set only through the spec's `release:`.

## Data contracts

- `schemas/spend-record-v1.schema.json`: one spend record, as `cost.py --records` emits
  it and gauge completes it. Unpriced sessions come as separate `kind: unpriced` lines.
- `jig status --json` version 1 (jig spec 139).
- servo's ledger lines (`launch`, `observe`, `settle`) and gate-log lines.
- hopper's pass record (hopper 001-03; the `started` line, `publish` and `pr` come from
  001-04, still a draft). gauge reads it tolerantly, and counts a `started` line and its
  later line as one pass.
- The registry: `{"version": 1, "projects": [{"id", "path", "deadline"?, "appetiteWindow"?}]}`.

## Trust boundaries

- **Sources are read, never written.** Git is only read (`log`, `ls-remote`). servo's
  `reconcile` is never called, because it appends to the ledger.
- **`cost.py` is third-party code from a pinned jig commit.** It runs with the user's
  rights over their own host logs. Its output is validated before use; a missing or
  incompatible copy exits 2 rather than reporting zero.
- **Private data:**
  - The registry and all reports stay on the owner's machine.
  - Fixtures are synthetic.
  - Reports omit working folders.

## Testing

- pytest over synthetic fixtures (`test/fixtures/pegboard/`), and temporary git
  repositories built inside the tests.
- Fake `jig` and `cost.py` commands stand in for the real ones; tests run the real ones
  only when they are configured.
- CI runs the tests on Python 3.9 and 3.12, plus ruff, `jig lint` and `jig check --pr --strict`.

## Packaging

One source tree, with committed host packages for Claude Code, Codex and Copilot CLI
generated from it, and one release zip per host via release-please (spec 021, copied
from hopper).
