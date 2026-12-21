---
status: Accepted
---

# ADR-0024: Count servo's readiness judge from its host log, attributed to the judge run

## Status

Accepted (2026-12-21) by the owner, who chose Option B1 ("Accept B1"). Proposed the same
day. Frame critique by a fresh Opus reviewer: framing sound, with changes. Because of it:

- B1 now has servo choose the session id before the call (`--session-id`) and record it
  on the `judge` entry, rather than read it from the reply;
- judge runs are kept apart from launch runs;
- the ledger's project is not used when `$SERVO_LEDGER` is shared;
- the slice comes only from a goal that is a slice id;
- the "not found" count is split into its cases.

Raised by `ramboz/gauge` issue 11 and left out of the speed fix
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

### Option B: attribute the existing log record to the judge run (chosen, as B1)

Keep the host log record as the only spend, and give it the judge run's project, run id
and goal. Two ways to find the record:

- **B1, by session id (chosen).** servo picks a UUID before the call, passes it as
  `claude -p --session-id <uuid>`, and writes it as `session_id` on the `judge` entry.
  gauge's servo reader then reads `judge` entries as judge runs, kept apart from launch
  runs, and joins by that session id. The match is exact. Because the id is written
  before the call, it also covers a timeout, an unreadable reply and a cost that is
  unknown (no `settle`). This needs one small change in servo, which is a public
  sibling. A variant, reading `session_id` from the reply into `settle`, was set aside
  in the frame critique: a call with no usable reply would leave a log with no link.
- **B2, by time and folder (rejected).** Match a record whose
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

**We will count servo's readiness judge only from its Claude Code session log
(Option B1).** We will attribute that record to the judge run. The link is the session
id that servo chooses with `--session-id` and writes on the judge's `judge` entry. Until
a ledger carries it, a judge call stays `unattributed` (Option C's behaviour).

How this keeps the rules:

- **No double counting.** The host log record is the only amount. The `settle` amount
  and the `reserved` ceiling are never added to spend. gauge may at most compare them
  with the record in a warning.
- **Unit.** USD (`host: claude`), the record's own unit. The ledger's `unit: usd` must
  agree. If it doesn't, the join is skipped with a warning.
- **Attribution source.**
  - `run_id` is `judge-<hex>`.
  - `project` is the project whose ledger holds the entry. That fills a null project,
    never a project that cost.py or the registry named. It's skipped when
    `$SERVO_LEDGER` is set, because then every project reads the same ledger.
  - `activity` is `evaluate`, with `activity_source: run`, replacing only `guess` or
    `none`.
  - Only when the judge's `goal` is a slice id (`NNN-MM`, as for launches), that slice
    is set with `item_source: run`, in ADR-0022's precedence.
  - Unpriced sessions of a judge run get the same project.
- **Unknown, never zero.**
  - A judge call adds no amount of its own. gauge counts the window's judge calls (by
    the same `--since` and `--host` as the report) in three groups:
    - attributed;
    - not found: an id is recorded but there is no host record, for example because
      the log was cleaned up;
    - no id: written before servo recorded one, so its cost may still be in
      `unattributed`.

    None of them is ever shown as 0 USD or as the settled amount. A judge whose host
    never started (servo settles `spent: 0`) left no log and is not counted.
  - A matching record the host hasn't priced yet stays "not yet priced".

## Consequences

- The judge's cost moves from `unattributed` into its project, and into its release
  when the goal is a slice. Totals don't change, because the cost was already counted.
- gauge's servo reader learns a second run kind, returned apart from launch runs.
  Judge runs have no `end`, so mixing them in would make `gauge status` see open runs,
  and they must stay out of run counts, stalled-run attention and hopper joins.
- The fix needs a servo release that passes `--session-id` and writes it on the `judge`
  entry. It works only for judge calls made after that release.
- If servo ever adds `--no-session-persistence` to the judge, the call leaves the host
  logs. Then only Option A could count it, and this ADR must be revisited.

## Assumptions

- `claude -p` saves the session to disk unless `--no-session-persistence` is given. This
  holds whatever `--setting-sources` says.
- `claude -p --session-id <uuid>` makes that UUID the session's id (it is in the CLI's
  help), and it is the session id cost.py reports for the same log.
- cost.py's spend records keep `cwd` and the per-call `at`, and cost.py keeps treating
  temporary folders as scratch with no project.
- The servo ledger that gauge reads for a project (`gauge/servo.py` `ledger_path`) is
  the one `metered_judge` writes for that target.
