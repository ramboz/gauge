---
status: done
release: gauge-v1
---

# 019: Where the spend went: `gauge spend`

> Drafted 2026-12-17 on `v1-poc` from the owner's decisions relayed that day. Only the owner marks it `ready`.

## Problem

cost.py attributes spend to a task and a ticket from what each session's log shows. It
can't see:

- servo runs;
- hopper claims;
- shaper releases.

So spend from an unattended run, or on a release, isn't attributed. The owner wants
spend by project, activity, release, spec and slice, with no silent guesses.

## In scope

- One join across the 018 adapters, following the precedence in
  [ADR-0022](../../decisions/adr-0022-spend-record-and-attribution.md).
- A rollup by any dimensions, reported per host in that host's own unit.
- **Source shares and missing values:**
  - every rollup shows how much of its amount rests on each evidence source;
  - spend without a value for a dimension shows as `unattributed`;
  - sessions the host hasn't priced yet show as "not yet priced".
- `--json` (the contract) and `--md` (tables for the host skill).

## Activity taxonomy (working default, for the owner's approval)

| Activity | Comes from |
|---|---|
| `shape` | shaper skills |
| `spec` | jig `spec` and `jig tag task=spec` |
| `architecture` | jig `decide`, `Plan` |
| `implement` | jig `build`, and hopper-launched runs by default |
| `fix` | jig `fix`, debug agents |
| `review` | jig `review`, `jig:reviewer` |
| `evaluate` | servo `judge`, `quality-gate`, `spec-oracle` |
| `dispatch` | hopper, servo `ready`, coordinating agents (cost.py's `coordinate`) |
| `research` | `Explore`, search agents |
| `other` | everything else, with the raw kind kept |

## Not in scope

- Price conversion, or cross-unit totals.
- Release progress and forecasts (020).
- Writing anything other than stdout.

## Slices

- [019-01: Join and attribution precedence](slice-01-join.md)
- [019-02: `gauge spend` rollup and output](slice-02-rollup.md)

## Deviation log

- **019-01 AC 3:** the claim branch also applies when a record does have a run id, but
  the run gives no slice. This follows ADR-0022's order: when the run gives no slice,
  branch is the next evidence.
- **019-01 AC 6:** "hopper-launched" means a hopper pass with outcome `launched` for that
  run id. A servo run started by hand keeps its run id and slice, but its guessed
  activity stays a guess. When a run's goal is not a slice, the slice falls back to that
  launched pass's slice. Since 018-07, a pass with only a `started` line (still running
  or killed) counts as hopper-launched too.
- **019-02 AC 3:** a null `agent` groups as `main`, not `unattributed`, because jig's
  cost.py uses null to mean the main agent, which is known, not missing. The exception is
  a remainder record (`priced: remainder`, spend the host counted but never itemised).
  There a null agent means not itemised, so it reads `unattributed`.
- **019-02 AC 5:** the JSON object also carries `by`, the dimensions it was grouped by.
  `--host` limits the report to that host rather than showing the others as "no spend
  found".
