---
status: done
---

# 004: A test fetches cost.py and can read the developer's real host logs

**Bug id:** `B-tests-reach-real-logs`

## Symptom

Found in the second whole-branch review of v1. `test/test_registry.py`'s
`test_registry_is_never_written` runs `gauge status` with a valid registry and sets
neither `GAUGE_COST_PY` nor any host-log folder. `gauge status` collects spend, so:

- with a cold cache, `cost.locate()` fetches jig's `cost.py` from
  raw.githubusercontent.com into the user's `~/.cache`, on every CI run;
- with a warm cache, it runs the real `cost.py` over the developer's real
  `~/.claude`, `~/.copilot` and `~/.codex` logs.

This breaks the AGENTS.md boundary (tests never read real host logs or reach the
network) and `docs/architecture.md` ("tests run the real ones only when they are
configured").

## Cause

Isolation was per test. Each test that reached spend had to stub `GAUGE_COST_PY` itself,
and one didn't.

## Expected

Every test runs with:

- the host-log folders (`CLAUDE_CONFIG_DIR`, `COPILOT_HOME`, `CODEX_HOME`) pointed at
  empty temp folders;
- `XDG_CACHE_HOME` and `HOME` in a temp folder;
- network fetches blocked;
- `GAUGE_COST_PY` pointed at a stub, unless the run configures a real one, as the
  opt-in real-tool test does.

`GAUGE_JIG` is left as the run sets it. A `jig` found on `PATH` only reads the
synthetic fixture repo, which touches neither host logs nor the network.

A test can still set its own values.

## How it is fixed

The defect and its fix both live in the test infrastructure (`test/conftest.py`). So
`jig teeth` can't prove a red on the base: it runs the fixed conftest there too, and
reports `TEETH_VACUOUS`. Rewriting the test only to force a red would prove nothing.

The fix is therefore recorded against the slice criterion it restores, not as a
`Jig-Bug`: 018-06 AC 5 says tests use a stand-in `cost.py`, and only the configured test
runs the real one. `test/test_isolation.py` checks the isolation. Run against the
conftest at 411effc, with the proxy pointed at a closed port, all four of its tests fail
by assertion. Without that, the network test actually reached out; the sandbox's proxy
refused it.
