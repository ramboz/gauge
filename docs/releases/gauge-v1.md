# Release Plan: gauge v1: pegboard spend and release lens

## Status

`shipped` (owner decision, 2026-12-22; committed 2026-12-17)

First released as `v1.0.0-beta.1`, a GitHub pre-release. All 19 slices of specs 017–021
are done. The [release-check criteria](#release-check-criteria) at close:

- **Spend:** met. On the owner's Mac, with `v1.0.0-beta.2`, `gauge spend` matched
  `cost.py` for Claude Code, Codex and Copilot.
- **Status:** partly met. It shows this release at 19/19, but the forecast read
  `unknown (insufficient-history)`: v1 reached `main` as one squash commit.
- **Skills:** partly met. The CLI in each host package prints the status table. Nobody
  has recorded running the skill itself inside each host.

Allowed statuses: `candidate`, `committed`, `shipping`, `shipped`, `dropped`.
Do not move a plan from `candidate` to `committed` without an explicit user
decision.

## Problem / Baseline

- **Current baseline:** gauge v0.2 is a Node localhost dashboard showing milestone cards.
  - Its spend figures cover Claude Code only, priced from an illustrative table.
  - It has no activity, spec or release breakdown.
  - One test fails.
  - It has no way to read the pegboard's newer sources: jig v3, shaper, servo v1, hopper.
  - See [the research note](../research/gauge-modernization.md).
- **Problem this release addresses:** the owner can't see where AI spend goes by
  project, activity, release and spec, or whether each release will hold, without
  opening logs by hand.
- **Why now:** jig v3, servo v1 and hopper are in beta. hopper's unattended passes and
  servo's spend caps make spend per slice the thing to watch.

## Appetite

- **Time or attention this release is worth (set by the owner, 2026-12-17):**
  - about two weeks of attention;
  - product code under `gauge/`: at most about 2.0K non-test lines; stop and re-shape
    at 2.6K;
  - release tooling under `scripts/`: copied from hopper and counted separately, at most
    about 600 lines;
  - not counted: tests, generated `hosts/`, workflow and manifest files, skill text.
- **Fixed constraints:**
  - Python 3.9+ standard library (ADR-0020).
  - Read-only toward every source.
  - No server or HTML (ADR-0021).
  - Spend comes from jig's cost.py at a pinned commit, never copied (ADR-0022).
  - Three hosts from the first release.
  - jig v3 as a plugin (ADR-0023).
- **Variable scope:**
  - the attention queue's inputs beyond the forecast;
  - git-history reconstruction depth;
  - the Claude Code statusline item (deferred).

## Solution Outline

- **Proposed shape:** one CLI, `gauge`, with two commands:
  - `gauge spend` and `gauge status`, each printing `--json` or `--md`;
  - one `gauge` skill per host that runs it and shows the markdown.
- **Main user-facing path:** the owner asks the host "what did checkout-v2 cost, and will
  it hold?". The skill runs `gauge status --md` and `gauge spend --by release,activity --md`
  and shows the tables.
- **Important non-goals:**
  - generic (non-pegboard) releases and specs;
  - people or team dimensions;
  - slice or session status detail;
  - pushing observations anywhere.

### Vertical Scopes (delivery order)

1. **Ground:** a Python skeleton running in CI, jig v3 as a plugin, the v2 scaffold and
   the Node code gone (spec 017).
2. **Sources:** read-only adapters for the registry, jig v3, shaper, servo v1, hopper and
   host spend through cost.py, each tested on the synthetic fixtures (spec 018).
3. **Where the spend went:** `gauge spend` joins the adapters by the ADR-0022 precedence
   and reports any dimensions with source shares and `unattributed` (spec 019).
4. **Will it hold:** `gauge status` gives per-release progress, the forecast tiers, RAG
   and the attention queue (spec 020).
5. **On every host:** a `gauge` skill per host, host packages, CI and release-please with
   one zip per host (spec 021).

## Risks / Rabbit Holes

- **Risk: cost.py's per-record JSON output isn't in jig yet.**
  - Why it matters: scope 3 can't report real spend without it.
  - Retirement path:
    - Specs 018 and 019 are built against the fixtures and the schema.
    - The jig session is asked to emit spend-record v1.
    - The pin is set once it lands.
- **Risk: reconstructing release progress from git history is slow or wrong on large
  repos.**
  - Why it matters: the forecast needs at least two spaced observations.
  - Retirement path: bound the history walk, and report `unknown (insufficient-history)`
    rather than guess.
- **Risk: the attention queue grows into a planning tool.**
  - Why it matters: it drifts out of the read-only lens.
  - Retirement path: keep ADR-0013's explained, deterministic ordering and its fixed
    inputs.

## No-Gos

- This release will not:
  - write to any source repository, servo ledger or hopper file;
  - keep a price table or convert between units;
  - parse appetite or handoff prose for numbers or links;
  - build HTML or run a server.

## Cutline

### Include

| Item | Evidence | Rationale |
|---|---|---|
| Specs 017–021 | owner decisions, 2026-12-17 | the v1 shape the owner chose |

### Defer

| Item | Evidence | Rationale |
|---|---|---|
| Claude Code statusline item | owner, 2026-12-17: "later" | single host, needs a cache |
| Generic releases and specs (ADR-0010 adapter) | owner: "that can come later" | pegboard first |
| Team or people dimension | ADR-0017 | unchanged |

### Split

| Item | Evidence | Rationale |
|---|---|---|
| _none yet_ | | |

### Risk-First

| Item | Evidence | Rationale |
|---|---|---|
| 018-06 (cost.py runner) | depends on jig's new output | settle the contract first |

## JIG Handoff

- Candidate JIG specs or slices: 017, 018, 019, 020, 021 (all `draft`).
- New JIG work to draft: a statusline spec, after v1.
- Patch-ready instructions, if any: none.
- Non-mutating notes:
  - cost.py's per-record output is jig's work. gauge only pins it.

### Architecture appetite

- **Investment posture (upper bound):** at most about 2.0K product lines.
  - Every adapter is a function from files or a command to plain dicts.
  - No framework, no plugin system, no cache unless a measured run is too slow.
- **Over-investment no-gos:**
  - an adapter registry or plugin loader;
  - a persistent observation store;
  - a schema-validation library.
- **Spike (architectural risk to retire early):** cost.py's per-record output against
  spend-record v1.

## Release-Check Criteria

- **Before this release can ship:**
  - On a machine with all three hosts' logs, `gauge spend --md` agrees with
    `cost.py`'s own totals for each host.
  - `gauge status --md` shows a release with progress and a forecast tier.
  - Each host's skill prints both tables.
- **Evidence to inspect:**
  - the CI run;
  - a smoke test of the release zips;
  - one real `gauge spend` report, kept private and never committed.
- **Known missing signals:** Codex spend is in tokens only. It is shown apart and never
  priced.
