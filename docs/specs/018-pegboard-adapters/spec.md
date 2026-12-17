---
status: draft
release: gauge-v1
---

# 018: Read-only adapters for the pegboard's sources

> Drafted 2026-12-17 on `v1-poc` from the owner's decisions relayed that day. Only the owner marks it `ready`.

## Problem

Each pegboard tool keeps its own records in its own format:

- jig v3: specs and slices, `release:` links, trailers;
- shaper: release plans;
- servo v1: a run ledger and gate logs;
- hopper: passes and claim branches;
- the hosts: session logs, read through jig's cost.py.

Neither the spend report (019) nor the release status (020) can be built until each
source is read into plain records with known keys.

## In scope

- One adapter per source, each a read-only function from files or a command to plain
  dicts.
- A missing source reads as "none", never as an error, and never as zero spend.
- Each adapter is tested on `test/fixtures/pegboard/`.
- The project registry, which maps a project to its folder and to its curated targets
  (deadline, appetite window).
- **Join keys:**
  - slice id `NNN-MM`;
  - spec `NNN`;
  - release slug;
  - session id;
  - `PEGBOARD_RUN_ID`;
  - claim branch `hopper/NNN-MM`.

## Not in scope

- Joining across sources and reporting (019, 020).
- Generic, non-pegboard releases and specs (later, per the owner).
- Writing to any source, ledger or passes file.
- Copying jig's cost.py ([ADR-0022](../../decisions/adr-0022-spend-record-and-attribution.md)).

## Depends on

- 017-01.
- jig spec 139 (`jig status --json`, `release:`), on jig branch
  `claude/v3-factory-gaps`.
- 018-06 also needs jig to add a per-record JSON output to `v3/tools/cost.py`.
  The coordinating session has asked for it.
- hopper 001-03 ACs 5 and 13 (pass record with run id). servo `ready launch` and its
  ledger (`claude/v1-factory-gaps`).

## Open questions for the owner

1. **Registry location:** `$GAUGE_CONFIG`, else `~/.config/gauge/config.json`. The draft
   says this, and never inside a source repo (ADR-0005).

## Slices

- [018-01: Project registry](slice-01-registry.md)
- [018-02: jig v3 adapter](slice-02-jig.md)
- [018-03: shaper adapter](slice-03-shaper.md)
- [018-04: servo adapter](slice-04-servo.md)
- [018-05: hopper adapter](slice-05-hopper.md)
- [018-06: Host spend through jig's cost.py](slice-06-cost.md)
