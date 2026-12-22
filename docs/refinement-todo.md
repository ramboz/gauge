# Refinement todo: gauge

Deferred decisions and later work, each with its trigger. Items resolved before gauge
v1, and items tied to the removed Node dashboard, are in `main`'s history of this file.

## Before v1 merges to main

### ~~Drop the `v1-poc` push trigger from CI~~ (done 2026-12-18)

`.github/workflows/ci.yml` also runs on pushes to `v1-poc`, which slice 017-03 needed for
its green run.

**Trigger:** when `v1-poc` merges to `main`. Remove the branch from `on.push.branches`,
along with its test in `test/test_ci.py`.

### One whole-branch review before merge

Each slice was reviewed on its own as it was built. `jig check --pr` from `v1-poc` to
`main` expects one `Jig-Review` that covers every slice in the range.

**Trigger:** before opening the `v1-poc` → `main` pull request. Run one fresh review of
the whole branch, record its trailer, and check that `jig check --pr` passes.

### ~~Bump the cost.py pin to the jig merge commit~~ (done 2026-12-18)

`gauge/cost.py` pinned jig `v3-poc` at 00f9126, the merge of jig PR #289. The file was
byte-identical to the earlier pin. On 2026-12-21 every jig pin moved to
`v3.0.0-beta.14`: `cost.py`, `.claude/settings.json` and `jig-check.yml`. Later that
day `cost.py` alone moved to 96267fe, the merge of jig PR #349, for `--cache` (bug 005).

### ~~Move the jig pins to the next tag~~ (done 2026-12-19)

`.claude/settings.json`, `jig-check.yml` and the Copilot and Codex commands in AGENTS.md
pin jig `v3.0.0-beta.12` (0e083e0), which includes spec 146, so gauge's bug-fix proofs
pass `jig check --pr` against `main` on every host. The interim `v3-poc` fb6e1cb pin, and
its Claude Code caveat, are gone.

### ~~Decide whether gauge's CI runs `jig check --pr --strict`~~ (done 2026-12-19: yes)

Since jig beta.12 (spec 152), `jig check --pr` fails only on a committed secret, a false
test or review claim, or a missing base. Other gaps, such as a missing review or
`TEETH_ENV`, are warnings in the job summary. gauge's `jig-check.yml` ran it without
`--strict`, so an unreviewed slice no longer failed CI. jig advises `--strict` for repos
whose PRs come from unattended agents. The owner chose it on 2026-12-19 ("Use strict in
CI"): any gap fails the job.

### ~~Drop `release-as` after the first release~~ (done 2026-12-20)

`.github/release-please-config.json` pins the first release to `1.0.0-beta.1` with
`release-as`, and keeps prerelease versioning (`beta`). Once `v1.0.0-beta.1` is out,
`release-as` has to go, or every later release PR proposes the same version.

**Trigger:** right after the `v1.0.0-beta.1` release PR merges.
`release-as` is gone, so the next release PR should propose `1.0.0-beta.2`.
`bootstrap-sha` stays: release-please reads from the `v1.0.0-beta.1` tag now, so it no
longer matters, and it keeps pre-v1 history out if the tag is ever lost. v1 reached
`main` as one squash commit (#3), so v1 is one entry in the first changelog, beside #5.

## Reports

### Statusline speed

Spec 022 built `gauge statusline` (Claude Code only) and computed the line on every run.
On the owner's Mac that took 77 s cold and 12.5 s warm, with `cost.py`'s cache from #12
(2026-12-22). Spec 024 now serves a cached line and refreshes it with a background
refresh once it is 15 minutes old, so the statusline itself is instant.

The refresh itself still costs about 12.5 s warm. Most of that is `cost.py` emitting
every host's records (9 s), then `jig status` and git for every registered repo (3 s).
Ways to make it cheaper:

- a `cost.py` mode scoped to one project, so a refresh reads only that project's records;
- reading only the current project's jig sources, not every registered repo's;
- caching closed periods so they are not reprocessed: git history by commit, spend by
  finished day.

**Trigger:** when refreshes are too slow or too costly on a real machine, such as lines
that keep showing an age, or when `gauge status` itself is too slow.

### Dedicated `no-measurable-scope` forecast reason

jig v3 has no `dropped` status: every slice counts in a release's total, so a zero
denominator means a release with no slices, which reads `unknown (no-slices)`. Whether a
release whose slices are all abandoned in prose needs its own reason and attention tier
is open; this is carried over from ADR-0012's gap.

**Trigger:** when the case shows up on a real release.

### Activity taxonomy

v1 uses ten activities, with cost.py's `coordinate` folded into `dispatch` (spec 019).
The owner hasn't confirmed the list beyond approving spec 019.

**Trigger:** when a report shows a large `other` share, or the owner asks for a split.

## Sources

### Generic, non-pegboard releases and specs

These come after v1 (owner, 2026-12-17). The generic-doc adapter (ADR-0010) is the
starting point.

**Trigger:** when the owner adds a project that doesn't use jig or shaper.

### Shaper target date

The owner may want shaper plans to carry a target date of their own. Until they do,
targets are curated in gauge's registry and never parsed from appetite prose (ADR-0011).

**Trigger:** if shaper adds a structured date field.

### Freshness beyond committed history

`done_at` and release progress come from committed history. Work on unmerged branches
or in worktrees doesn't count until it lands.

**Trigger:** when a real report misleads because of it.

### hopper pass record: `started`, `publish` and `pr`

hopper 001-03 is `done` and writes one line per pass, with no `verdict`; the tests pin
that shape (slice 018-07). The `started` line, `publish` and `pr` come from hopper 001-04,
which is still `draft`, so hopper writes none of them yet. gauge already reads all three,
but shows `publish` and `pr` in no report.

**Trigger:** when the owner marks hopper 001-04 `ready`. Check the fixture and tests
against it, then decide whether a report should show `publish` and `pr`.

## Later scope

### Hosted small-team access and a people dimension

These are out of v1. The push topology in ADR-0007/0008 is not carried forward; a
hosted version would need a new decision.

**Trigger:** after v1 ships, and only if the owner wants others to see it.
