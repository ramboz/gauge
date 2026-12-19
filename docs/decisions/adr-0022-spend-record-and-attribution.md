---
status: Accepted
---

# ADR-0022: Spend comes from jig's cost.py; gauge owns the joins and reports

## Status

Accepted (2026-12-17) by the owner, who approved the gauge v1 plan to the coordinating session ("Approve all"). Proposed the same day. The owner chose to "build on top of" jig's `v3/tools/cost.py`
rather than take it over (2026-12-17).

## Context

jig v3's `cost.py` reads the session logs of Copilot CLI, Claude Code and Codex. It
reports spend in each host's own unit:

- credits for Copilot CLI;
- USD from the host's own totals for Claude Code;
- tokens for Codex.

Its accuracy is measured against real logs, and it has 74 tests. It already attributes
task and ticket from `jig tag`, subagent types, skills, commits and files touched.

It doesn't know about:

- shaper releases;
- servo runs;
- hopper passes.

The jig session is adding a per-record JSON output to it, with
`schemas/spend-record-v1.schema.json` as the target.

## Options considered

### Option A: run cost.py at a pinned jig commit; gauge adds the joins (chosen)

gauge gets cost.py in one of two ways:

- fetched from `ramboz/jig` at a pinned commit, the way hopper's `jig-check.yml` fetches
  the checker;
- from a configured path to a jig checkout.

gauge reads its per-record JSON and adds:

- release, through jig's `release:`;
- run id, through the servo ledger and the hopper passes;
- the reports.

### Option B: copy cost.py into gauge and own it

Rejected by the owner. It would mean two copies to keep in sync, and it breaks the "use
siblings, don't copy them" rule.

### Option C: write a new log reader in gauge

Rejected. It throws away measured accuracy and reimplements Claude's price fitting, the
handling of Codex forked threads, and the handling of `/clear` shared totals.

## Decision

- **Source of spend:** we will run jig's cost.py at a pinned commit, or from a configured
  checkout. Records are accepted only when they validate against spend-record v1.
- **Units:** amounts stay in the host's own unit. Units are never converted or summed
  across hosts, and gauge keeps no price table.
- **Missing values:** a null dimension is reported as `unattributed`, with its share. A
  session the host hasn't priced yet is counted as "not yet priced", never as 0.
- **Spec and slice precedence:** a record's spec and slice take the strongest evidence
  available, in this order:
  1. `jig tag item=`
  2. run id (servo ledger / hopper pass)
  3. claim branch `hopper/NNN-MM`
  4. `Jig-Spec` trailer
  5. spec or slice file touched
  6. request text
  7. none
  - cost.py fills 1 and 4–7. gauge fills 2 and 3, which override 4–7.
  - Release is never set directly. It comes only from the spec's `release:`.
- **Activities:** `shape`, `spec`, `architecture`, `implement`, `fix`, `review`,
  `evaluate`, `dispatch`, `research`, `other`.
  - cost.py's own kinds are mapped onto these: `coordinate`→`dispatch`, `debug`→`fix`,
    `docs`/`ship`/`compaction`→`other`.
  - A guessed activity keeps `activity_source: guess`.

## Consequences

- gauge depends on a jig commit at run time. A missing or incompatible cost.py exits 2
  with a message naming the pin. It never reports zero spend.
- Changes to cost.py's accuracy reach gauge when the pin is bumped, not before.
- gauge can't report spend until jig ships the per-record output. Until then, gauge's
  fixtures stand in.

## Assumptions

- cost.py's per-record output carries, for each record:
  - host, session, time, amount and unit;
  - model, agent, skill;
  - its task kind and the source of that kind;
  - spec and slice with their evidence;
  - `jig tag` pairs;
  - the session's `cwd` and git branch;
  - and it lists sessions with no host total separately.
- `PEGBOARD_RUN_ID` is minted by servo `ready launch`, and the same id appears in servo's
  ledger and in hopper's pass record (servo `claude/v1-factory-gaps`; hopper 001-03
  AC 13).
