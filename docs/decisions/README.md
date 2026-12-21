# Decisions

> Status: Draft (wizard-generated)
>
> Architectural Decision Records for Gauge. Nygard convention: immutable
> after acceptance. New decisions supersede old ones — never edit an accepted ADR.

## Index

- [ADR-0001: (untitled)](adr-0001-runtime-zero-deps.md) — The dashboard is a local, single-user tool that must outlive framework churn and never block on a broken install. ((unknown))
- [ADR-0002: (untitled)](adr-0002-compass-snapshot-contract.md) — Compass is deliberately read-only: it reports in chat and persists nothing, so "what did compass say last" has no data source. ((unknown))
- [ADR-0003: Reframe project-dashboard onto Gauge portfolio product](adr-0003-reframe-onto-gauge-portfolio-product.md) — The fork began as `project-dashboard`: a local, zero-dependency viewer over Jig-managed projects. (2026-07-13, Accepted)
- [ADR-0004: Central observation and history contract](adr-0004-central-observation-history-contract.md) — Gauge must separate source-owned project state from the private portfolio history it derives. (2026-07-13, Superseded)
- [ADR-0005: Symmetric source and state isolation](adr-0005-symmetric-source-state-isolation.md) — Accepted ADR-0004 requires Gauge to reject a `stateDir` nested inside a configured source project, but its rule is one-directional. (2026-07-13, Accepted)
- [ADR-0006: Single instance, two-layer derivation (current-state and history-derived)](adr-0006-two-layer-derivation.md) — ADR-0003 places both per-project status/progress reporting and cross-project analytics (observed pace, deadline confidence, categorical risk, attention ranking) on Gauge's side of the authority boundary. (2026-08-02, Accepted)
- [ADR-0007: Invert collection from central pull to edge push for the team tier](adr-0007-invert-collection-central-pull-to-edge-push.md) — The shipped runtime collects by **central pull**. (2026-08-03, Accepted)
- [ADR-0008: Ingest identity, attestation, and freshness-aging contract for pushed observations](adr-0008-ingest-identity-attestation-freshness.md) — ADR-0007 fixes the push topology — edge clients push observation-v1 to an authenticated central ingest, pull remains the fallback, and derivation stays central — but leaves three decisions open that any ingest slice must settle before it can be built. (2026-08-03, Accepted)
- [ADR-0009: Project-shape profile contract — location, precedence, and one-repo→N-entries](adr-0009-project-shape-profile-contract.md) — Gauge's Jig adapter hardcodes the artifact layout to `<repoRoot>/docs/{specs,bugs,decisions,releases}` and assumes **one repository is one portfolio entry**. (2026-08-03, Accepted)
- [ADR-0010: Convention-generic doc adapter — jig layout becomes a preset](adr-0010-generic-doc-adapter.md) — Gauge's one adapter hardcodes jig's folder-per-spec convention as if it were the generic notion of a spec, so projects with a valid non-jig spec layout observe as blank. (2026-08-03, Accepted)
- [ADR-0011: Goal and deadline source strategy for the local pull loop](adr-0011-goal-deadline-source-strategy.md) — The local pull MVP still lacks the input every downstream layer depends on: a per-project **goal** and **deadline**. (2026-08-05, Accepted)
- [ADR-0012: Forecast confidence: minimum-evidence rule for on_track/at_risk vs unknown](adr-0012-forecast-confidence-minimum-evidence.md) — Spec 009-02 derives a per-project forecast/risk read — `on_track` / `at_risk` / `unknown` — in the history-derived layer ([ADR-0006](adr-0006-two-layer-derivation.md)). (2026-08-05, Accepted)
- [ADR-0013: Cross-project attention-overlay policy for the global queue](adr-0013-attention-overlay-policy.md) — Spec 009-03 builds the **global attention queue** — a single cross-project ordering that answers "which project deserves attention next, and why" — in the history-derived layer, downstream of forecast/risk ([ADR-0006](adr-0006-two-layer-derivation.md)). (2026-08-05, Accepted)
- [ADR-0014: Per-project worktree-hygiene scoping](adr-0014-worktree-hygiene-artifactroot-scoping.md) — Worktree hygiene (`scanWorktreeOnlyDocs` in `src/scan.mjs`) surfaces documents that exist only inside an abandoned `.claude/worktrees/*` checkout and would be lost if the worktree were deleted. (2026-08-06, Accepted)
- [ADR-0015: Worktree lifecycle state via a local push-proxy](adr-0015-worktree-lifecycle-state-local-pr-proxy.md) — ADR-0014 made worktree hygiene report the docs that live only in a worktree and are genuinely at risk. (2026-08-06, Accepted)
- [ADR-0016: Optional GitHub PR resolution over the push-proxy](adr-0016-optional-github-pr-resolution.md) — ADR-0015 classifies worktrees with a fully-local **push-proxy**: a worktree whose HEAD is on a non-mainline remote ref is treated as "likely an open PR". (2026-08-06, Accepted)
- [ADR-0017: Reframe onto the manager/portfolio lens: analytics scope and reconstructable/captured history](adr-0017-reframe-onto-manager-lens.md) — ADR-0003 reframed the inherited project-dashboard POC onto the **Gauge portfolio product** — a private, read-only, cross-project delivery view. (2026-08-07, Accepted)
- [ADR-0018: Date-independent forecast for appetite-shaped work](adr-0018-date-independent-forecast.md) — [ADR-0012](adr-0012-forecast-confidence-minimum-evidence.md) makes a **concrete deadline the first gate** of every forecast: `deriveForecast` (`src/derive.mjs`) returns `unknown('deadline-unknown')` the moment the profile `deadline` is absent or the literal `unknown`, before any pace is computed. (2026-08-13, Accepted)
- [ADR-0019: Reframe gauge as the pegboard's spend and release lens](adr-0019-pegboard-spend-and-release-lens.md) — Spend goes down to spec and slice; progress, forecast, RAG and attention stay at release level. Narrows ADR-0017. (2026-12-17, Proposed)
- [ADR-0020: Python 3.9+ standard library, with pytest](adr-0020-python-stdlib-runtime.md) — Supersedes ADR-0001. (2026-12-17, Proposed)
- [ADR-0021: The host is the UI: a CLI plus one skill per host](adr-0021-host-is-the-ui.md) — No server or HTML; a statusline comes later. (2026-12-17, Proposed)
- [ADR-0022: Spend comes from jig's cost.py; gauge owns the joins and reports](adr-0022-spend-record-and-attribution.md) — Pinned cost.py, host units, unattributed reported, attribution precedence. (2026-12-17, Proposed)
- [ADR-0023: Use jig v3 as a plugin, retire the v2 scaffold, ship like hopper](adr-0023-jig-v3-plugin-and-sibling-tooling.md) (2026-12-17, Proposed)
- [ADR-0024: Count servo's readiness judge from its host log, attributed to the judge run](adr-0024-servo-judge-cost-attribution.md) — The judge's call is already in a Claude Code log, counted as unattributed; attribute it by session id instead of adding a second source. (2026-12-21, Proposed)

## Format

Each ADR lives at `docs/decisions/adr-NNNN-<slug>.md`. Title: `# ADR-NNNN: <Title>`.

Required sections: Status, Context, Decision Options Considered, Recommended Decision, Consequences.

## When to write an ADR

- Hard-to-reverse decisions
- Decisions that affect multiple modules or the public API
- When a contract changes in a breaking way
- When the `architect` subagent produces a proposal that is accepted
