---
status: done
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
- [018-07: hopper's current pass record](slice-07-hopper-pass-record.md) (added 2026-12-19)

## Deviation log

- **018-01:** a relative registry `path` is rejected (it would resolve against whatever
  folder gauge runs in). The ACs don't name this rejection; it names the entry and exits 2
  like the others.
- **018-04:** outside a git repository, the ledger is read from
  `<project>/.servo/ledger.jsonl`, because that is where servo writes it there. AC 1 names
  only the git common dir.
- **018-05:** the fixture's pass records follow the shape hopper proposed in its draft
  001-03 (`outcome` split from `verdict`). The owner settles that shape with hopper.
- **018-07:** replaces 018-05 AC 1's "one record per line": hopper 001-04 (draft)
  adds a `started` line before the closing one, and gauge counts the two as one pass.
  hopper 001-03's single lines read as before. `verdict` is still read, for older records
  only. A `launch-failed` pass never ran its command, so it isn't hopper-launched, even
  after a `started` line.
- **018-06 AC 1:** the pin (commit and SHA-256) lives in `gauge/cost.py` as `PIN`, not
  in a separate `gauge/pins.py`.
- **018-06 AC 4:** the runner raises `CostError`, naming the pin. Turning that into
  exit 2 happens in the `gauge spend` command (019-02 AC 7), which didn't exist yet.
- **018-06 AC 6:** jig's `cost.py --records` now maps its own task words to the schema's
  activities. gauge maps only records whose activity is missing or outside the schema.
  The raw word is kept in `task` and `source_task`. Only on that fallback path, for a
  word gauge doesn't know, is it also copied to `tags.task`, and never over a real
  `jig tag task=`.
