---
status: done
---

# 005: `gauge status` re-reads every host's whole history and takes minutes

**Bug id:** `B-status-reads-all-history` (GitHub issue 11)

## Symptom

During the owner's unattended test runs, `gauge status --md` took 90 s, then 189 s, for
one registered project. The numbers were right: spend per slice matched servo's ledger
and the host's own figure. The time grows with every session the machine has ever run,
not with the registered projects.

## Cause

Profiled on a frozen copy of a busy machine's logs (11 GB, about 4,500 logs):

- jig's `cost.py --records` takes about 89 s of a 93 s `gauge status`: Copilot 56 s,
  Codex 18 s, Claude Code 15 s. gauge's own work takes about 4 s.
- `cost.py` parses every log on every run, though few logs change between two runs.

The fixes the issue suggests, other than a cache, fall short:

- **A start date:** `cost.py` reads every Claude Code log even with `--since`. It needs
  them for running totals and fitted prices, and a start date could drop spend that
  belongs to an open release.
- **Skipping logs of unregistered projects:** Claude Code's prices are fitted across all
  its sessions, so skipping logs changes how a session's cost splits between calls.
- **One cache per host:** Copilot and Claude Code logs change every hour on a busy
  machine, so most runs would miss it.

A parsed log also depends on other logs: calls already counted in another log, Codex
fork history, and project names. Only `cost.py` knows all of that. So the owner chose,
on 2026-12-21, to add the cache to `cost.py` (jig spec 155), not to gauge.

## Expected

A repeat run reads only the logs that changed, and the output is the same.

## How it is fixed

- jig spec 155 adds `cost.py --cache DIR`.
- gauge pins a `cost.py` that has the option and passes
  `<user cache>/gauge/cost-cache`, its own folder. gauge never writes to host logs.
- A `$GAUGE_COST_PY` from before spec 155 rejects `--cache`. gauge then runs it again
  without the option, so the records are the same, only slower.

`test/test_cost.py` proves the fix:

- `test_keeps_parsed_logs_in_gauge_own_cache_folder` fails by assertion on the base:
  `--cache` is missing from `cost.py`'s arguments.
- `test_a_cost_py_without_cache_runs_again_without_it` covers the older `cost.py`.

`cost.py`'s own tests in jig cover when an entry still holds.

## Not in this fix

servo's readiness judge cost is missing from gauge's spend. servo records it as a
`judge` and `settle` pair, with an amount and no session id. gauge's spend comes only
from host logs, so counting it would make servo's ledger a second source of spend.
ADR-0022 does not cover that, so it needs the owner's decision and a slice of its own.
