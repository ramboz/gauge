# Refinement todo: gauge

Open questions, most of them about the parked commands, each with what would bring it up again. Nothing here is planned.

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

## Later scope

### Hosted small-team access and a people dimension

These are out of v1. The push topology in ADR-0007/0008 is not carried forward; a
hosted version would need a new decision.

**Trigger:** after v1 ships, and only if the owner wants others to see it.
