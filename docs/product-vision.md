> Status: Active. Reframed 2026-12-17 by
> [ADR-0019](decisions/adr-0019-pegboard-spend-and-release-lens.md) (spend and release
> lens), [ADR-0020](decisions/adr-0020-python-stdlib-runtime.md) (Python) and
> [ADR-0021](decisions/adr-0021-host-is-the-ui.md) (the host is the UI). Earlier
> framings (ADR-0003, ADR-0017) are history.
>
> What gauge is, for whom, and why. Mechanics live in [architecture.md](architecture.md);
> the v1 cutline lives in [releases/gauge-v1.md](releases/gauge-v1.md).

# Vision: gauge

## Identity

- **Vision:** gauge is the pegboard's read-only lens on AI spend and releases. For each
  of a person's projects it answers two questions:
  - Where did the AI spend go?
  - Will each release hold?
- **Tagline:** gauge: know what the work cost, and whether the release will make it.
- **On the pegboard:**
  - jig owns specs and slices;
  - shaper owns release plans;
  - servo owns readiness and spend caps for unattended runs;
  - hopper dispatches slices.

  gauge reads all of them, and the hosts' own session logs (Claude Code, GitHub Copilot
  CLI, Codex), and writes to none of them.
- **The line it doesn't cross:**
  - Spend goes down to the spec and slice, because a slice is what hopper dispatches and
    servo caps.
  - Progress, forecast and attention stay at release level.
  - Slice and session detail belong to the engineer's own tools; gauge doesn't rebuild
    them (ADR-0019, narrowing ADR-0017).

## Target users

- **v1:** one person running several projects on the pegboard, on any of the three
  hosts.
- **Later:** a small trusted group, and a people dimension. Both are deferred.

## What it reports

- **Spend:** by project, activity, release, spec, slice, host, model and agent.
  - Each host's spend stays in that host's own unit: Claude Code in USD, Copilot CLI in
    credits, Codex in tokens. Units are never converted or added together.
  - Every figure says which evidence attributed it.
  - Spend that can't be attributed is reported as `unattributed`, with its share.
  - Sessions the host hasn't priced yet are counted as not priced, never as zero.
- **Release state:**
  - per shaper release: progress (slices done out of total), a forecast tier, and a RAG
    colour;
  - across projects: an explained attention queue of what needs a hand next.

## Principles

- **Derive, never ask.** Everything comes from what the tools and hosts already record.
  The only hand-curated inputs are each project's targets (deadline, appetite window),
  kept in the registry.
- **Unknown, never zero.** Missing evidence reads `unknown` or `unattributed`, with a
  reason. It never reads as zero or healthy.
- **No invented prices.** gauge keeps no price table. Spend comes from jig's `cost.py`,
  which uses the hosts' own records (ADR-0022).
- **Read-only and private.**
  - Source repositories, ledgers and logs are never written.
  - Spend and transcripts are private to the owner.
  - Reports never print a session's working folder.
- **The host is the UI.**
  - A CLI prints JSON for tools and markdown for people.
  - A `gauge` skill on each host shows the tables.
  - There is no server and no HTML.

## Success criteria (v1)

- On a machine with all three hosts' logs, `gauge spend` agrees with `cost.py`'s own
  per-host totals, and says how much of each total rests on each kind of evidence.
- `gauge status` shows each shaper release's progress, forecast tier and RAG colour, and
  the attention queue explains its order.
- Each host's `gauge` skill prints both reports.

## Out of scope

- Generic, non-pegboard releases and specs. They come later, with a generic-doc adapter
  (ADR-0010).
- A hosted multi-user service, pushing observations anywhere (ADR-0007/0008 are not
  carried forward), and people or team analytics.
- Changing any project's priorities, statuses or plans.
