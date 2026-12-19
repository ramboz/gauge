# Synthetic pegboard fixtures

Everything here is made up: no real transcripts, prompts or machine paths. One story runs
across every source gauge's adapters read (see `docs/research/gauge-modernization.md` §4),
so the joins can be tested end to end.

- Project `acme/shop` lives at `/w/shop` (`registry.json` maps the folder to the project).
- shaper plan `checkout-v2` (`repo/docs/releases/`). jig spec `007-cart` links to it with
  `release: checkout-v2`. Spec `008-orphan` links to a plan that doesn't exist, so it
  should produce a warning.
- hopper claimed slice `007-02` (`repo/.hopper/passes.jsonl`). servo launched run
  `a1b2c3d4e5f6` (`git-common/servo/ledger.jsonl`, which stands in for
  `<git common dir>/servo/ledger.jsonl`). Claude session `c-run-0001` ran it on branch
  `hopper/007-02`, tagged it with `jig tag`, and committed with a `Jig-Spec` trailer.
- Claude session `c-att-0002` is an attended review of `007-01` by a `jig:reviewer`
  subagent, with no tag.
- Claude session `c-live-0003` has no `cost-state` total yet. It must read as not yet
  priced, never as 0.
- Copilot session `p-rev-0004` is a tagged review of `007-01`, worth 5.0 credits.
- Codex thread `x-0005` is untagged and worth 9,000 tokens. Its spec and slice stay
  unattributed.
- `repo/jig-status.json` is a canned `jig status --json` (jig spec 139, version 1).

The host logs follow the formats jig v3's `v3/tools/cost.py` reads. Its tests write them
the same way. Run on this folder, cost.py prints $1.50 for Claude (2 sessions, 1 left out
as unpriced), 5.0 credits for Copilot and 9,000 tokens for Codex. Those are the totals in
`expected.json`.

To regenerate, change the files by hand: there's no generator in the repo, because the
language decision is still open.

`repo/.hopper/passes.jsonl` follows hopper's pass record: slice 001-03 (`v`, `at`, `slice`,
`host`, `outcome`, `reasons`, `branch`, `run_id`, `command`, `exit`) plus the `started`
line, `publish` and `pr` from 001-04, still a draft. It holds 2 passes in 3 lines: the launched pass wrote a
`started` line and then a `launched` line with the same run id.

`cost-records.jsonl` is what jig's `cost.py --records` printed for these host logs at the
commit pinned in `gauge/cost.py` (8 spend records and 1 unpriced line). The 018-06 tests
use it as the output of a stand-in `cost.py`.
