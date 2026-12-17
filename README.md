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

> Status: v1 is being built on branch `v1-poc`. The commands exist but report "not built
> yet" until their specs land.

```sh
python3 -m gauge --help        # or bin/gauge --help
```

Python 3.9 or later, standard library only.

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
