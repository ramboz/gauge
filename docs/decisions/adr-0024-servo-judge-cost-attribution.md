---
status: Proposed
---

# ADR-0024: Count servo's readiness judge from its host log, attributed to the judge run

## Status

Proposed (2026-12-21). Raised by `ramboz/gauge` issue 11 and left out of the speed fix
(gauge PR 12) because it needs the owner's decision. Builds on
[ADR-0022](adr-0022-spend-record-and-attribution.md) and does not change it.

## Context

servo's `ready` skill asks a judge whether an unattended run may start. In servo
1.0.0-beta.4 (`skills/ready/ready.py`, `run_judge` and `metered_judge`):

- the judge is one `claude -p --output-format json --max-budget-usd 1` call. It runs
  from a fresh `tempfile.TemporaryDirectory(prefix="servo-judge-")`, with
  `JUDGE_ISOLATION = ("--tools", "", "--permission-mode", "plan", "--setting-sources", "")`;
- before the call servo writes a ledger entry `{"kind": "judge", "run_id": "judge-<hex>",
  "goal", "host": "claude", "unit": "usd", "reserved": 1}`. After it, servo writes
  `{"kind": "settle", "run_id", "spent", "source": "judge_reply"}`, where `spent` is the
  reply's `total_cost_usd`. When the cost is unknown, there is no `settle`. Every entry
  gets an `at` from `ledger.append`. No entry carries a session id.

**The judge's call is already in a host log.** `JUDGE_ISOLATION` doesn't include
`--no-session-persistence`. Claude Code's help says that flag is what stops a `--print`
session being saved to disk. So each judge call leaves an ordinary Claude Code session
log, and the pinned `cost.py --records` reads it like any other session. Its folder is
the temporary one, under `/var/folders/…` on macOS or `/tmp/…` on Linux.

- `cost.py`'s `project_of()` treats that folder as scratch (`SCRATCH`), so the record has
  no project.
- gauge's `spend.join` then finds no registered project containing that `cwd`, so the
  record keeps `project: null`.
- `gauge/servo.py` `fold()` starts a run only from a `launch` entry, so the judge's
  ledger entries are skipped. The record gets no run id either.

The result: the judge's cost is **already counted once in gauge's totals**, in the
host's own unit (USD), but under `unattributed`. It is missing from `--project`,
`--release` and `--spec` views. So the gap is attribution, not a missing source.
(This was read from servo's and cost.py's code and from the CLI's help. No session log
was opened.)

The constraints are ADR-0022's:

- spend comes only from host logs through the pinned cost.py, so there's no second source;
- amounts stay in the host's unit;
- what can't be attributed is shown as `unattributed`, with its share, never dropped;
- unknown is never shown as zero.

## Options considered

### Option A: a spend record built from servo's `settle` amount

gauge would turn each judge `settle` into a record, with `amount: spent`, `unit: usd`,
`host: claude`, project from the ledger, and `run_id`.

Rejected:

- **It counts the call twice.** The same call is already in the host log, and nothing in
  the ledger names which log record to remove.
- Removing log records by guesswork would make gauge's totals depend on a heuristic.
- It adds the second source of spend that ADR-0022 rules out. A judge whose cost is
  unknown would have no `settle` at all. Showing the `reserved` 1 USD in its place
  would report a ceiling as spend.

### Option B: attribute the existing log record to the judge run (recommended)

Keep the host log record as the only spend, and give it the judge run's project, run id
and goal. Two ways to find the record:

- **B1, by session id (recommended).** servo already reads `session_id` from
  `claude -p` JSON replies elsewhere (its agent loop's `_session_id_of`). We'd ask servo
  to add the reply's `session_id` to the judge's `settle` entry, and to the ledger when
  the cost is unknown. gauge's `fold()` would accept `judge` as a run start and collect
  session ids from it, as it does for `launch` and `observe`. The match is exact. It
  needs one small change in servo, which is a public sibling.
- **B2, by time and folder (fallback, not recommended alone).** Match a record whose
  `cwd` basename starts with `servo-judge-` and whose `at` falls between a judge entry's
  `at` and its `settle`'s `at`. This needs no servo change. But it depends on servo's
  folder prefix, which isn't a contract. Two judges running at once in different repos
  can't be told apart, and a call with no `settle` has no end time. On any ambiguity
  the record would stay `unattributed`.

### Option C: leave it as it is, and say so in reports

The cost already appears in the totals as `unattributed`. A note in `gauge spend` would
say that readiness judge calls are part of that share. This needs no code join.

Rejected as the end state, though it's an honest interim: a release's spend leaves out
the judge calls made to start its runs, and the `unattributed` share grows with every
`ready` call.

## Decision

Pending the owner. Recommended: **We will count servo's readiness judge only from its
Claude Code session log (Option B1).** We will attribute that record to the judge run.
The link comes from the `session_id` that servo will write to the judge's `settle`
entry. Until a ledger carries it, a judge call stays `unattributed` (Option C's
behaviour).

How the recommended option keeps the rules:

- **No double counting.** The host log record is the only amount. The `settle` amount
  and the `reserved` ceiling are never added to spend. gauge may at most compare them
  with the record in a warning.
- **Unit.** USD (`host: claude`), the record's own unit. The ledger's `unit: usd` must
  agree. If it doesn't, the join is skipped with a warning.
- **Attribution source.**
  - `run_id` is `judge-<hex>`.
  - `project` is the project whose ledger holds the entry. That overrides a null
    project, never a project cost.py named.
  - `activity` is `evaluate`, with `activity_source: run`, replacing only `guess` or
    `none`.
  - If the judge's `goal` is a slice id, that slice is set with `item_source: run`, in
    ADR-0022's precedence.
- **Unknown, never zero.**
  - A judge entry with no matching host record (the log was cleaned up, or the call
    never started) adds nothing. gauge reports it as a count of judge calls not found
    in host logs, never as 0 USD and never as the settled amount.
  - A matching record the host hasn't priced yet stays "not yet priced".

## Consequences

- The judge's cost moves from `unattributed` into its project, and into its release
  when the goal is a slice. Totals don't change, because the cost was already counted.
- gauge's `fold()` learns a second run kind. Judge runs must not be counted as launches
  in run counts or hopper joins.
- The fix needs a servo release that writes `session_id` to judge entries. It works only
  for judge calls made after that release.
- If the owner picks B2 as well, gauge takes on a dependency on servo's temporary
  folder prefix. That should then be written down as a servo contract.
- If servo ever adds `--no-session-persistence` to the judge, the call leaves the host
  logs. Then only Option A could count it, and this ADR must be revisited.

## Assumptions

- `claude -p` saves the session to disk unless `--no-session-persistence` is given. This
  holds whatever `--setting-sources` says.
- The `--output-format json` reply carries `session_id`, and that is the session id
  cost.py reports for the same log.
- cost.py's spend records keep `cwd` and the per-call `at`, and cost.py keeps treating
  temporary folders as scratch with no project.
- The servo ledger that gauge reads for a project (`gauge/servo.py` `ledger_path`) is
  the one `metered_judge` writes for that target.
