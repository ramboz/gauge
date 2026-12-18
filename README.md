# gauge

gauge is the pegboard's read-only lens on AI spend and releases. For each project it
answers two questions:

- **Where did the spend go?** By project, activity, release (shaper), spec and slice (jig),
  in each host's own unit: Claude Code in USD, Copilot CLI in credits, Codex in tokens.
- **Will each release hold?** Release progress, forecast, RAG health, and which project
  needs a hand next.

It is a command-line tool. `gauge spend` and `gauge status` print JSON or markdown, and
a `gauge` skill on each host (Claude Code, Codex, GitHub Copilot CLI) shows the tables in
the chat. gauge never writes to the projects it reads, and it never turns an unknown
value into zero.

> Status: v1 is being built on branch `v1-poc`. `gauge spend` works; `gauge status`
> reports "not built yet" until spec 020 lands.

```sh
python3 -m gauge --help        # or bin/gauge --help
```

Python 3.9 or later, standard library only.

## `gauge spend`

```sh
gauge spend [--by DIMS] [--since YYYY-MM-DD] [--host claude|copilot|codex]
            [--project OWNER/NAME] [--json | --md]
```

`DIMS` is a comma list of `project`, `activity`, `release`, `spec`, `slice`, `host`,
`model`, `agent`, `skill`, `session`, `month`. The default is `project,activity`.
Markdown (`--md`) is the default output: one table per host, plus the evidence shares.

Each host is reported in its own unit: Claude Code in USD, Copilot CLI in credits,
Codex in tokens. Units are never added together.

- A dimension with no value shows as `unattributed`.
- A session the host hasn't priced yet is counted in `not_yet_priced`, never as zero.
- `agent` reads `main` for the main agent. Spend the host never itemised reads
  `unattributed`.
- A host with no spend has `total: null` and the text "no spend found".

`--json` prints one object, the contract for other tools:

```json
{"v": 1, "by": ["release", "slice"],
 "hosts": {
  "claude": {"unit": "usd", "total": 1.5, "sessions": 2,
             "groups": [{"key": {"release": "checkout-v2", "slice": "007-02"},
                         "amount": 1.2, "share": 0.8, "calls": 3, "sessions": 1}],
             "item_sources": {"tag": 0.8, "request": 0.2},
             "activity_sources": {"tag": 0.8, "subagent": 0.15, "guess": 0.05},
             "not_yet_priced": 1},
  "copilot": {"unit": "credits", "...": "..."},
  "codex": {"unit": null, "total": null, "sessions": 0, "groups": [],
            "item_sources": {}, "activity_sources": {}, "not_yet_priced": 0}},
 "warnings": []}
```

- `item_sources` gives the share of the amount resting on each kind of spec and slice
  evidence: `tag`, `run`, `branch`, `trailer`, `file`, `request` or `none`.
- `activity_sources` does the same for activity.

Spend comes from jig's `cost.py` at a pinned commit (set `GAUGE_COST_PY` to use a jig
checkout instead). Projects come from the registry, read from `$GAUGE_CONFIG`, else
`~/.config/gauge/config.json`:

```json
{"version": 1, "projects": [{"id": "owner/name", "path": "~/code/name"}]}
```

Exit code 2 means gauge can't report: no registry, or `cost.py` missing or failing.

## Read more

- Release plan: [docs/releases/gauge-v1.md](docs/releases/gauge-v1.md)
- Why it looks like this: [docs/research/gauge-modernization.md](docs/research/gauge-modernization.md)
- Decisions:
  - [ADR-0019: spend and release lens](docs/decisions/adr-0019-pegboard-spend-and-release-lens.md)
  - [ADR-0020: Python standard library](docs/decisions/adr-0020-python-stdlib-runtime.md)
  - [ADR-0021: the host is the UI](docs/decisions/adr-0021-host-is-the-ui.md)
  - [ADR-0022: spend from jig's cost.py](docs/decisions/adr-0022-spend-record-and-attribution.md)
  - [ADR-0023: jig v3 plugin and sibling tooling](docs/decisions/adr-0023-jig-v3-plugin-and-sibling-tooling.md)
- Specs: [docs/specs/](docs/specs/)

## Provenance and license

The original POC and design were created by
**[@Kyarha](https://github.com/Kyarha)** and shared through
[Jig issue 91](https://github.com/ramboz/jig/issues/91). gauge preserves that
provenance. The original author and gauge contributors release the project under the
[MIT License](LICENSE).
