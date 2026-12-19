# Conventions

> **Changes to this file require the owner's explicit approval.** This version was
> rewritten for gauge v1 (Python, jig v3) with the owner's approval of 2026-12-17.

Each rule is given as **Rule**, **Why** and **How to apply**.

## Product

**Rule:** Never write to configured source repositories, host session logs, servo's
ledger or hopper's passes file.
**Why:** gauge is an observer. Its readers must be able to trust that running it changes
nothing.
**How to apply:**
- Adapters only read.
- Tests that touch a source check that it is unchanged afterwards (`git status --porcelain`,
  or byte comparisons).

**Rule:** Keep provenance and unknown states. An unknown value is never reported as zero
or as healthy.
**Why:** A silent zero or a guessed value misleads more than a gap does.
**How to apply:**
- A null dimension is reported as `unattributed`, with its share.
- A forecast without evidence reads `unknown`, with a reason.
- Every spend figure names the source of its attribution.

**Rule:** Targets (deadlines, appetite windows) are curated by hand, never parsed from
prose.
**Why:** Inference from prose was wrong once already (ADR-0011, ADR-0018).
**How to apply:**
- Targets come only from the registry.
- Release-plan appetite and handoff text are shown as they are, never mined.

## Code

**Rule:** Python 3.9+, standard library only, no runtime dependencies (ADR-0020).
**Why:** It installs anywhere the siblings do, with nothing to break.
**How to apply:**
- No third-party imports in `gauge/`.
- Keep 3.9 syntax (`ruff` `target-version = "py39"`).
- CI runs 3.9 and 3.12.

**Rule:** Tests use pytest, and lint uses ruff (`ruff.toml`).
**Why:** These are the same tools jig, servo and hopper use.
**How to apply:**
- Write a test first, per acceptance criterion.
- Use synthetic fixtures under `test/fixtures/`.

## Specs and decisions

**Rule:** Work follows jig v3, installed as a plugin, never copied (ADR-0023).
**Why:** One workflow across the pegboard, with gates CI can re-check.
**How to apply:**
- Specs and slices live in `docs/specs/NNN-name/` with numbered acceptance criteria.
- Commits carry `Jig-Spec` / `Jig-Bug` and `Jig-Review` trailers.
- `jig lint` stays clean.
- Only the owner marks a spec or slice `ready`.

**Rule:** Closed ADRs are never edited. A change of mind is a new ADR that supersedes or
narrows the old one.
**Why:** The record must show what was decided, and when.
**How to apply:** Add `docs/decisions/adr-NNNN-<slug>.md` with status `Proposed`. Only
the owner accepts it.

## Git

**Rule:** Conventional commit titles with a scope, for example `feat(spend): …` or
`docs(specs): …`.
**Why:** release-please reads them, and pull-request titles are gated the same way.
**How to apply:** Use the types `feat`, `fix`, `perf`, `docs`, `chore`, `refactor`,
`test`, `build` and `ci`. Start the subject in lowercase, with no trailing period.

## Data

**Rule:** Never commit or log secrets. Private portfolio data is sensitive.
**Why:** Spend, transcripts and project lists are private to the owner.
**How to apply:**
- No real transcripts, prompts or user paths in fixtures or tests.
- Reports never print a session's working folder.
- The registry lives outside the repo (`~/.config/gauge/` or `$GAUGE_CONFIG`).
