# gauge: agent guide

gauge is the pegboard's read-only lens on AI spend and releases. It reports where spend
went, by project, activity, release (shaper), spec and slice (jig). It also reports
whether each release will hold: progress, forecast, RAG health and an attention queue.
Read [README.md](README.md) for the overview.

## Read first

| Document | Why |
|---|---|
| [docs/releases/gauge-v1.md](docs/releases/gauge-v1.md) | Release plan: appetite, no-gos, cutline |
| [docs/decisions/](docs/decisions/) | ADRs. 0019–0023 set the v1 shape; 0001–0018 are history |
| [docs/specs/](docs/specs/) | Specs and slices, in jig v3 format (017 onwards is v1) |
| [docs/conventions.md](docs/conventions.md) | Rules. Edits need the owner's approval |
| [docs/research/gauge-modernization.md](docs/research/gauge-modernization.md) | Why v1 looks like this |

## How we build: jig v3 as a plugin

jig is installed as a plugin, never copied into this repo (ADR-0023).

- **Claude Code:** `.claude/settings.json` declares the `jig-v3` marketplace, pinned to a
  release tag, and enables `jig-v3@jig-v3`. Until jig tags spec 146, the pin is a `v3-poc`
  commit instead. jig's Claude marketplace entry still installs the beta.10 plugin from
  that commit, so under Claude Code `jig check --pr` against `main` fails on gauge's bug
  proofs until the tag lands. CI, Copilot and Codex get spec 146.
  1. Trust the folder when asked.
  2. Install the plugin once per clone:
     `claude plugin install jig-v3@jig-v3 --scope project`.
  3. Run `/reload-plugins` or start a new session.
  Cloud sessions ignore marketplaces that a repo declares. Add the plugin to your
  claude.ai account instead.
- **GitHub Copilot CLI:**
  `copilot plugin marketplace add ramboz/jig#fb6e1cb91c12946557cf9340862b892623cdb5e2`, then
  `copilot plugin install jig-v3@jig-v3`.
- **Codex:** `codex plugin marketplace add ramboz/jig#fb6e1cb91c12946557cf9340862b892623cdb5e2`, then
  `codex plugin add jig-v3@jig-v3`.

Run `jig where` once to print the exact `jig` command path for your host.

The workflow:

1. **Features:** the `spec` skill writes `docs/specs/NNN-name/` with numbered acceptance
   criteria. Then, per slice:
   - `build`: test first, commit with a `Jig-Spec: NNN-MM` trailer;
   - a fresh `review`: adds the `Jig-Review` trailer;
   - set `status: done`.
2. **Bugs:** the `fix` skill, with `jig teeth` proving the test fails before the fix.
3. **Decisions:** the `decide` skill, in `docs/decisions/`.
4. `jig lint` stays clean, and `jig check --turn` must print `jig check: ok` before you
   say a turn is done.
5. Only the owner moves a spec or slice from `draft` to `ready`.

When upgrading jig, bump the marketplace `ref` in `.claude/settings.json`, `JIG_REF`
in `.github/workflows/jig-check.yml` and the Copilot and Codex commands above together.
The `cost.py` pin in `gauge/cost.py` (commit and SHA-256) moves on its own.

## Stack

- Python 3.9+, standard library only (ADR-0020). CI (slice 017-03) runs 3.9 and 3.12.
- Tests with pytest under `test/`.
- ruff, configured in `ruff.toml`.
- The package is `gauge/`; the CLI is `python3 -m gauge` or `bin/gauge`.
- Synthetic fixtures live in `test/fixtures/pegboard/`. Never commit real transcripts,
  prompts or paths from a user's machine.

## Boundaries

- **Read-only:** gauge reads source repositories, host session logs, servo's ledger and
  hopper's passes. It never writes to any of them.
- **No price table:** spend stays in each host's own unit (USD, credits, tokens). It
  comes from jig's `v3/tools/cost.py` at a pinned commit, which is never copied here
  (ADR-0022).
- **Unknown, never zero:** values gauge can't attribute are reported as `unattributed`,
  with their share. Sessions the host hasn't priced yet are reported as not priced. A
  forecast without evidence reads `unknown`, with a reason.
- **Targets are curated:** deadlines and appetite windows live in the registry. They are
  never parsed from release-plan prose.
- **The host is the UI** (ADR-0021): `--json` for tools, `--md` for people. No server and
  no HTML.
