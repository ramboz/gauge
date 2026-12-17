---
status: Accepted
---

# ADR-0020: Python 3.9+ standard library, with pytest

## Status

Accepted (2026-12-17) by the owner, who approved the gauge v1 plan to the coordinating session ("Approve all"). Proposed the same day. The owner chose this on 2026-12-17. Supersedes
[ADR-0001](adr-0001-runtime-zero-deps.md); its zero-runtime-dependency rule carries over.

## Context

gauge is the only Node tool on the pegboard. jig v3, servo v1, hopper and shaper are all
Python 3.9+ standard library with pytest, and they share their CI, packaging and release
scripts.

The spend data comes from jig's `cost.py`, which is Python. Most of gauge's 6.4K lines of
Node are being retired anyway:

- the server and HTML page (ADR-0021);
- the capture hooks;
- the price-table cost module.

## Options considered

### Option A: Python 3.9+ stdlib, pytest (chosen)

The same language as the siblings. hopper's CI, packaging and release scripts can be
copied as they are. gauge calls cost.py in its own language.

### Option B: stay on Node 18, zero dependencies

Rejected. gauge would keep a second toolchain, its own CI and release scripts, and a
process boundary to every sibling, all for code that is mostly being deleted.

## Decision

We will write gauge in Python 3.9+, using the standard library only. Tests use pytest
and lint uses ruff, at the versions hopper pins. The Node runtime is deleted on `v1-poc`
and stays in `main`'s history.

## Consequences

- No runtime dependencies: `pip` installs nothing beyond gauge itself.
- The Node test suite (8.8K lines) is retired, not ported. Each new slice brings its own
  tests.
- The forecast, RAG and attention logic is rewritten from its ADRs, not translated from
  `derive.mjs`.

## Assumptions

- The hosts that run gauge have Python 3.9 or later, as they do for jig and servo.
