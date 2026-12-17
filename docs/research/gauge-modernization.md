# Gauge modernization: a scripted spend lens for the pegboard

> Status: research note, 2026-12-17. Branch `v1-poc` (from `main` at `f6f649f`).
> Nothing here is decided. Owner decisions are listed at the end; until they come
> back, no gauge code is deleted or rewritten.
>
> The owner's ask (2026-12-17): revisit gauge alongside jig v3, servo v1, hopper and
> shaper. It should run scripted with minimal UI, ideally with the host as the UI so no
> HTML is built or served. It must track granular spend per project, activity, release
> (shaper) and spec (jig), through adapters for what the pegboard provides. Generic
> releases and specs come later.

## 1. What works today, and what doesn't

Evidence, gathered in this container (Node 22, Python 3.13):

| Check | Result |
|---|---|
| `npm test` (599 tests) | 572 pass, **1 fails**, 26 skipped. The failure is `run(): in-process capture writes a record…` (`test/session-stop-hook.test.mjs:216`). It fails every time, also when run alone (0 records instead of 1), so it's a real regression in the SessionEnd capture path, probably from 014-04. I didn't diagnose it further because that path is on the drop list. |
| `node src/cli.mjs` with no config | Crashes with an uncaught `ENOENT` on `gauge.config.json`. There's no first-run message. |
| `node src/cli.mjs` with a 3-project config (gauge, jig v3, hopper) | Works. It prints observation-v1 JSON. The jig adapter reads v3 lowercase statuses (it upper-cases them) and counts specs and slices. It doesn't know about `release:` or trailers, and has nothing on spend. |
| `src/cost.mjs` | Claude Code only. It prices tokens from a hard-coded, "illustrative" price table, so the numbers are invented. It has no activity, spec or release attribution. |
| jig v3 `v3/tools/cost.py` on this container's `~/.claude` | Prints "no costs found in 1 session logs". The only transcript is this session, which has no `cost-state` record yet. This is the right behaviour (unknown, not $0), and it shows a live session isn't priced until the host writes a total. |
| jig v3 `test_cost.py` | 74 pass. Run on the synthetic fixtures in `test/fixtures/pegboard/`, `cost.py` gives the expected totals: $1.50, 5.0 credits, 9,000 tokens, with 1 session left out as not yet priced. |
| `jig lint docs/specs` (jig v3, branch `claude/v3-factory-gaps`) on gauge | 12 findings: v2 statuses `deferred` and `abandoned`, and one slice with no ACs. gauge's spec tree isn't v3-clean. |
| `jig status --json` on gauge and on hopper | Works on both: 16 specs and 46 slices on gauge, the 2 specs on hopper. This is the right input for a jig adapter. |

Two conclusions follow:

- **The plumbing works but answers the wrong question.** gauge reports milestone progress and RAG. The owner now wants *where the spend went*, and gauge can't answer that: no spend in Copilot or Codex, invented prices, and no breakdown by activity, spec or release.
- **The UI part never got going.** Most of the effort went into the card layout: specs 011, 012-design, 015 and 016, plus the servo design-eval gate.

### Keep / drop map

| Area (files) | Lines | Verdict | Why |
|---|---|---|---|
| `src/server.mjs`, `public/index.html` | 197 + 671 | **Drop** | The host becomes the UI (§2). |
| Manager card: `milestone.mjs`, `trends.mjs`, `team.mjs`, card parts of `observation.mjs`; specs 011/015/016; `.servo/design-eval/`, `oracle.sh` | ~1.3K | **Drop** | Built only to serve the HTML card. |
| SessionEnd/Start capture hooks: `session-*.mjs`, `live-tail.mjs`, `capture-hygiene.mjs`, `hook-install.mjs`, `scripts/session-*-hook.mjs` | ~600 | **Drop** | The hosts already keep complete session logs, and servo's Stop hook already records runs. gauge reads both when asked and needs no hook of its own. This is also where the failing test sits. |
| Forecast, RAG and attention (`derive.mjs`), `backfill.mjs`, `velocity.mjs` | ~700 | **Park** | Not in the ask. Bring back on the new stack once spend works, if it's still wanted. |
| `cost.mjs` and its price table | 604 | **Drop** | Superseded by cost.py's host-recorded totals (§4.1). |
| Project registry (`config.mjs`), state kept outside source repos (ADR-0005), read-only rule, provenance and freshness, "unknown, never zero" | concepts, ~260 lines of code | **Keep as rules**; port the small registry | These are what's worth carrying forward. |
| jig file adapter (`scan.mjs`, `discover.mjs`, `profile.mjs`, generic-doc preset) | ~1.1K | **Replace** | `jig status --json` takes over. The generic-doc adapter returns later, with generic specs. |
| Closed ADRs 0001–0018, specs 001–016, bugs | docs | **Keep unchanged** | Closed records stay as they are. New ADRs supersede them. |

## 2. Shape: a script, with the host as the UI

```
gauge spend  [--by project,activity,release,spec] [--since D] [--host H] [--json|--md]
gauge status [--json|--md]   # per project: active release, spec/slice counts, spend so far
```

- One CLI. It's read-only, makes no network call and writes no state. Each run re-reads the sources.
  - Host logs and git are the history. A cache can come later if a run gets slow.
- `--json` is the contract: spend records plus the rollup (§3). `--md` prints the same rollup as markdown tables, with each attribution source's share and an "unattributed" row.
- Each host gets one skill, `gauge`, that runs the CLI and shows the markdown unchanged. The host renders the tables, so the host is the UI.

### Host surfaces compared

| Surface | Claude Code | Copilot CLI | Codex | Fit |
|---|---|---|---|---|
| **Skill that runs the CLI and returns markdown tables** | yes | yes | yes | **Recommended.** Works the same on all three hosts, has no long-running process, and the output can be piped or committed. |
| Statusline (one line, refreshed each turn) | yes: a command gets session JSON on stdin, including the session's cost | not verified here | not verified here | A good *later* add-on on Claude Code ("this slice: $3.10 · release: $41"). It's one host only, has a tight time budget, and needs a cache. |
| Hook output (SessionEnd/Stop prints a summary) | yes | partly | partly | Noisy, and it runs whether or not anyone wants the report. Drop. |
| Local HTML page or server | — | — | — | Dropped, as the owner asked. |
| GitHub job summary or PR comment | — | — | — | Spend data is private, and nothing in the ask needs CI. Out. |

**Recommendation:** the skill with markdown tables, plus `--json` for hopper, servo or a later statusline. Then, if the owner wants it, a Claude Code statusline item as the first add-on. I couldn't check the Copilot and Codex statusline features from this container.

## 3. Spend data model

There is one record per priced unit of work: a model call where the host itemizes it, else a session remainder. The record lists every dimension. Anything not known is `null`, and the record names its evidence source.

```json
{"v": 1,
 "host": "claude|copilot|codex", "session": "…", "at": "2026-12-17T19:55:58Z",
 "amount": 0.42, "unit": "usd|credits|tokens",
 "model": "…|null", "agent": "jig:reviewer|null", "skill": "review|null",
 "project": "owner/name|null",
 "activity": "review", "activity_source": "tag|subagent|skill|run|guess|none",
 "release": "jig-v3|null", "spec": "139|null", "slice": "139-02|null",
 "item_source": "tag|run|branch|trailer|file|request|none",
 "run_id": "a1b2c3d4e5f6|null"}
```

- **Amount** is always in the host's own unit:
  - Copilot: credits, priced on every call.
  - Claude Code: USD from the host's own `cost-state` totals, split over calls by fitted per-model prices, as cost.py does.
  - Codex: tokens only.
  - gauge keeps no price table, and units are never converted or summed across hosts. Units are lowercase, matching servo's ledger.
- **Unattributed stays visible.** A `null` dimension is grouped as `unattributed`, never folded into another bucket. Every rollup prints each source's share of the amount (for example "spec: 38% tag · 21% run · 12% trailer · 29% unattributed").
  - A session the host hasn't priced yet is counted separately as "not yet priced (n sessions)", never as 0.

### Activity taxonomy (proposed)

| Activity | From `jig tag task=` | From subagent / skill | From run context |
|---|---|---|---|
| `shape` | — | shaper skills (`shape-release`, `cutline`, `scope-audit`, `release-slate`, `release-check`) | — |
| `spec` | `spec` | jig `spec`, clarify/elicit agents | — |
| `architecture` | `decide` | jig `decide`, `Plan` | — |
| `implement` | `build` | jig `build`, implementer agents | hopper-launched run (default) |
| `fix` | `fix` | jig `fix`, debug agents | — |
| `review` | `review` | jig `review`, `jig:reviewer` | — |
| `evaluate` | — | servo `judge`, `quality-gate`, `spec-oracle` | servo Stop-hook gate turns |
| `dispatch` | — | hopper skill, servo `ready` | — |
| `research` | — | `Explore`, search/fetch agents | — |
| `other` | any other value, kept raw in `tags` | names with no kind in them (`general-purpose`) | — |

- cost.py's other kinds fold in: `debug`→`fix`, `coordinate`→`dispatch`, `docs`/`ship`→`other`, `compaction`→`other` (flagged).
- The guess heuristic from cost.py is kept, but its result is labelled `activity_source: guess`. The README measures it as rough: 34 of 65 calls right. Use it for shares of a large total, never for one item.

## 4. Adapters (all read-only)

Each adapter fills only the dimensions it has evidence for. Joins happen in one place, in this order of precedence. The order puts per-call evidence (a tag) above per-run evidence above per-session evidence:

1. `jig tag item=`
2. run id (servo/hopper)
3. claim branch `hopper/NNN-MM`
4. `Jig-Spec` trailer on a commit made in the session
5. a spec or slice file touched
6. the request text
7. otherwise unattributed

### 4.1 Host session logs: Claude Code, Copilot CLI, Codex

- **Input:**
  - Claude Code: `$CLAUDE_CONFIG_DIR/projects/*/*.jsonl`. Per line: `type`, `sessionId`, `cwd`, **`gitBranch`**, `isSidechain`, `message.model`, `message.usage`, `requestId`, and `cost-state.totalCostUSD`.
  - Copilot CLI: `$COPILOT_HOME/session-state/<sid>/events.jsonl` (`session.usage_record`, `totalNanoAiu`).
  - Codex: `$CODEX_HOME/sessions/**/rollout-*.jsonl` (`session_meta`, `turn_context`, `token_count`).
- **Fills:** host, session, model, agent, skill, amount/unit, project (the recorded repository, or the git origin of `cwd`), activity from tags and subagent types, `jig tag` pairs, commits and their trailers, files touched, and the branch.
- **Seed: take over `jig/v3/tools/cost.py`.** It already handles all of the above, including copied Codex threads, `/clear` shared totals and price fitting. It's measured within $0.01 of Claude's own totals, and it ships 74 tests. gauge would split it into one reader per host plus an `attribute` module, and swap its output for the record above.
- jig would then drop or point at the tool. That's jig's call, and this note changes nothing in jig.
- **Limit seen here:** a session isn't priced until the host writes a `cost-state` line. In this container, the one live session reads as "no costs".

### 4.2 jig v3

- **Input:**
  - `jig status --json` (spec 139, on jig branch `claude/v3-factory-gaps`): `{"version":1,"specs":[{"id","path","status","release","slices":[{"id","path","status","spec_trailer","review"}]}]}`.
  - A fallback is needed while 139 isn't released: read `docs/specs/*/spec.md` and `slice-*.md` frontmatter (`status`, `release`) directly, files only.
  - Plus `git log` trailers `Jig-Spec: NNN-MM[,…]`, `Jig-Bug`, `Jig-Review`.
- **Join keys:** slice id `NNN-MM` → spec `NNN` → `release:` slug. A commit's `Jig-Spec` trailer gives commit → slices. `jig tag item=NNN-MM`, found in host logs, gives call → slice.
- **Fills:** spec, slice, release (via the spec), and spec/slice status for `gauge status`.

### 4.3 shaper release plans

- **Input:** `docs/releases/<slug>.md`, using shaper's `templates/release-plan.md`:
  - `# Release Plan: <title>`
  - `## Status` with one backticked value: `candidate|committed|shipping|shipped|dropped`
  - `## Appetite` and `## JIG Handoff`, shown as text, never parsed for numbers or links (the ADR-0011/0018 lesson).
- **Join key:** the slug, which is the file name. It is reached only through jig's `release:`. The JIG Handoff prose is never mined for spec links.
- **Fills:** release title and status, and a dangling-release warning when a `release:` slug has no plan file.

### 4.4 servo v1

- **Input:**
  - **Run ledger** `<git common dir>/servo/ledger.jsonl` (or `$SERVO_LEDGER`), append-only:
    - `launch`: `run_id`, `goal`, `host`, `unit`, `reserved`, `fingerprint`, `usage_file?`
    - `observe`: `run_id`, `session_id`, `log`, `spent`, `decision`
    - `settle`: `run_id`, `spent`, `source`
    - `override`
  - `ready.py spend status --target T [--goal G]` prints the same data as JSON with the ceiling and what's left.
  - **Per-turn gate log** `.servo/runs/<session>.jsonl`: `{turn, exit, composite, decision}`.
- **Join keys:** `run_id` (the `PEGBOARD_RUN_ID` servo mints and puts in the launch command) → `session_id` and host log path (from `observe`) → `goal`. When servo is launched with `--slice`, `goal` is expected to be the slice id. *To confirm with servo:* there's no field for that yet.
- **Fills:** run_id, a run's slice (via goal), and its unattended status. A settled ledger total cross-checks the sum gauge computes from host logs; a gap is shown, never patched over.
- gauge reads the ledger file directly. It doesn't import servo code or call `reconcile`, because reconcile appends to the ledger.
- `PEGBOARD_UNATTENDED` and `PEGBOARD_RUN_ID` are working names. gauge reads them from servo's records, not from its own environment.

### 4.5 hopper

- **Input:**
  - `.hopper/passes.jsonl`, one line per pass (001-03 AC 5): time, slice id, servo verdict, claim branch or none, command launched or none, exit code. Field names aren't fixed yet; the slice is `draft`.
  - Remote branches `hopper/<NNN-MM>`, the claim (ADR-0002).
- **Join keys:**
  - slice id
  - claim branch, which matches `gitBranch` in Claude transcripts and the worktree branch elsewhere
  - `run_id` read from the launched command's `PEGBOARD_RUN_ID=…`
- **Ask for hopper:** record `run_id` as its own field, and fix the field names before 001-03 is marked ready.
- **Fills:** slice for a dispatched run, activity `dispatch` for the pass itself, and refusal counts (`claimed-elsewhere`, servo refusals) for `gauge status`.

**Later, not now:** generic (non-pegboard) releases and specs, including gauge's own generic-doc adapter (ADR-0010), and GitHub PR state.

## 5. Language

**Recommendation: Python 3.9+, standard library only, pytest. Same as jig v3, servo, hopper and shaper.**

- **For:**
  - The spend seed (cost.py, 1,258 lines, plus 1,118 lines of tests) is Python. Rewriting it in Node is the riskiest port in the plan, because its accuracy is measured against real logs.
  - hopper's spec 002 packaging scripts (`build_host_packages.py`, `validate_manifests.py`, `build_release_zip.py`) and servo's CI can be copied, not rewritten.
  - One toolchain across the pegboard.
- **Cost:**
  - Roughly 6.4K lines of Node and 8.8K lines of tests are retired, not ported. Under the keep/drop map, almost all of it is dropped or parked anyway. What would have been ported (registry, read-only and unknown rules) is under 400 lines.
  - Gauge's own git history and `node:test` habits are lost.
  - ADR-0001 is superseded, though its zero-runtime-dependencies rule carries over to stdlib-only Python.
- **Alternative:** keep Node and port cost.py into it. That saves the language switch but costs a port of about 1.2K lines plus tests, and leaves gauge as the only Node tool, with its own CI and release scripts.

## 6. Consistency with the siblings

- **jig v3 as an installed plugin, as in hopper `fb21d40`:**
  - `.claude/settings.json` declares the `jig-v3` marketplace pinned to a tag and enables `jig-v3@jig-v3`.
  - `jig-check.yml` fetches the checker at a pinned commit.
  - `CODEOWNERS` protects the workflow and the pin.
  - `AGENTS.md` is the guide, and `CLAUDE.md` is a one-line pointer to it.
  - Copied machinery is limited to the CI job and CODEOWNERS, which are what jig's `adopt` skill installs.
- **CI and release like servo `v1-poc` and hopper spec 002:**
  - `ci.yml`: pytest on 3.9 and 3.12, ruff, manifest validation, `build_host_packages.py --check`
  - `pr-title.yml`
  - release-please (`simple`, `vX.Y.Z`), one zip per host
  - committed host packages under `hosts/{claude,codex,copilot}`, generated from one source
- **Retiring the v2 scaffold** (on `v1-poc`, after the owner says yes):
  1. Remove `scaffold.json`, `oracle.sh`, `.servo/design-eval/`, `docs/workflow.md`, `docs/memory/`, the v2 Hot Cache in `CLAUDE.md`, and the jig v2 secret-ignore block markers. The ignore lines themselves stay.
  2. Run jig v3 `adopt` for the 12 lint findings. It maps the old `deferred`/`abandoned` statuses so `jig lint` passes, without rewriting the old specs' content.
  3. `docs/conventions.md` is v2-era and can't be edited without the owner's approval: **keep, rewrite or retire it?** (decision 6)
  4. The product code goes in the same pass as the language switch (W0 below), never before the decisions.

## 7. Records needed (new ADRs only, all `Proposed`)

| ADR | Decision | Relation |
|---|---|---|
| 0019 | **Reframe gauge onto pegboard spend attribution.** gauge reports spend per project, activity, release, spec *and slice*, and spec/release status. Spend is the one place it goes below milestone level. It stays read-only, private and derive-don't-ask. Forecast, RAG and attention are parked. | Narrows ADR-0017's "never slices" (supersedes that clause only) and its dashboard surface. |
| 0020 | **Python 3.9+ stdlib, pytest** | Supersedes ADR-0001. Zero runtime deps carries over. |
| 0021 | **The host is the UI:** CLI JSON/markdown plus one skill per host; no server or HTML | Supersedes ADR-0001's single `index.html` and the 014/015 surfaces. |
| 0022 | **Spend record and attribution precedence:** host units, no price table, unattributed reported, the order in §4 | New. It's the contract hopper and servo can read. |
| 0023 | **jig v3 as a plugin; v2 scaffold retired; cost.py taken over from jig** | New. Coordinate with jig on the cost.py handover. |

## 8. Plan (build order: adapters first)

Line budgets count product code only. Tests, generated `hosts/`, workflows and skill text aren't counted, and release scripts are counted separately, as in hopper's plan.

| # | Work item | Acceptance criteria (summary) | Budget |
|---|---|---|---|
| W0 | **Ground:** Python skeleton, jig v3 plugin, retire v2 (after the decisions) | `gauge --help` runs on 3.9. The Node runtime, server and HTML are removed. `jig lint` is clean. `.claude/settings.json` pins jig-v3. Closed ADRs are untouched. | ≤ 100 |
| W1 | **Host-log adapters** (port of cost.py) | `gauge spend --json` emits v1 spend records for synthetic Claude, Copilot and Codex fixtures. The Claude total equals the fixture's `cost-state` within $0.01. A session with no total is reported as not priced, never 0. No price table. cost.py's tests are ported and pass. | ≤ 1,300 (mostly moved) |
| W2 | **jig adapter** | Reads `jig status --json` when available, else the frontmatter. Fills slice, spec and release by the §4 precedence, from `jig tag item=`, `Jig-Spec` trailers and files touched. `item_source` is set on every record. A dangling `release:` gives a warning. | ≤ 250 |
| W3 | **servo and hopper adapters** | A run in a synthetic ledger and passes file is joined to its session and slice through `run_id` and the `hopper/NNN-MM` branch. A settled-total mismatch is shown. Missing ledger or passes files mean "no runs", not an error. Nothing is written to either repo. | ≤ 250 |
| W4 | **shaper adapter** | Release title and status from `docs/releases/<slug>.md`. Appetite and handoff are shown as text and never parsed. | ≤ 120 |
| W5 | **Rollup, report and skills** | `--by` any dimensions. `--md` prints tables with per-source shares and `unattributed`. `gauge status` prints per-project release and spec state with spend. A `gauge` skill per host runs the CLI and shows the markdown unchanged. | ≤ 400 |
| W6 | **Packaging, CI and release** (copy hopper spec 002) | Three host packages from one source with a `--check` drift guard. CI as in servo. release-please with one smoke-tested zip per host. | scripts ≤ 600 |

**Total product appetite:** about 2.4K lines (stop and re-shape at 3K), against today's 6.4K.

## Owner decisions needed

1. **Language:** switch to Python 3.9 stdlib (recommended), or stay on Node and port cost.py.
2. **Host UI surface:** a skill with markdown tables on all three hosts (recommended), and whether a Claude Code statusline item follows as an add-on.
3. **ADR-0017 change:** accept the reframe (ADR-0019) where spend goes down to slices while status stays at milestone/release level, and park forecast, RAG and attention. Or keep those in scope.
4. **cost.py takeover:** gauge takes `jig/v3/tools/cost.py` and its tests, and jig later removes it or points at gauge. This needs the jig owner/session to agree.
5. **v2 scaffold retirement:** the removal list in §6 and running jig `adopt` on the old specs.
6. **`docs/conventions.md`:** keep, rewrite for v3, or retire. It can't be edited without the owner's approval.
7. **Activity taxonomy:** the ten kinds in §3, and whether `coordinate` folds into `dispatch`.
8. **Sibling contract asks** (for the coordinator to relay): hopper records `run_id` and fixes the `passes.jsonl` field names in 001-03. servo confirms that `goal` is the slice id when launched with `--slice`. Both should settle the `PEGBOARD_*` names.
9. **Fate of the old work:** delete the Node code on `v1-poc` in W0 (it stays in `main`'s history), or keep it under `legacy/` until v1 ships.
