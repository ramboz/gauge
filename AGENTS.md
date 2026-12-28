# gauge: guide for agents

You are on `v1-lean`, the branch where gauge is fitted to the leaner jig, servo and hopper. Its betas are released from here, `v1.0.0-beta.5` is the first.

## What gauge does

It is a command-line tool that only reads. It reports what was built, what it cost and what is stuck. For work that hopper did, that is `gauge
report`. For your own sessions, `gauge spend` shows where the spending went. It is one of four tools: jig guides, servo judges pull requests, hopper runs
workers, gauge reports.

## What gauge never does

- It is read-only: it never writes to a project, a session log, another tool's files or GitHub.
- It never starts, judges or merges anything.
- It has no price table and never converts units. Amounts are what the host reported.
- It never shows an unknown value as zero or as healthy.

## Read first

| File | For |
|---|---|
| [The plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md), in jig | What is being built across the four tools, and what must stay. It wins over everything older |
| [The status](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md), in jig | What is done and what is next |
| [docs/architecture.md](docs/architecture.md) | The commands, the modules, what the older commands don't see |
| [docs/conventions.md](docs/conventions.md) | Rules for the product, the code and the data. Only the owner changes it |
| [docs/lean/decisions.md](docs/lean/decisions.md) | Which earlier decisions still hold |

These, the [README](README.md) and the [vision](docs/product-vision.md) are current. **All other pages in `docs/`, the specs up to 024 included, describe gauge 1 beta or
older.** Don't follow them, and don't correct them. The decisions that decisions.md calls kept are the exception.

## What to work on

The way to a release candidate, in [spec 026](docs/specs/026-release-candidate/spec.md). `gauge report` is built: [spec 025](docs/specs/025-gauge-report/spec.md) and
[ADR-0025](docs/decisions/adr-0025-report-from-hoppers-log-and-github.md), with one point replaced by
[ADR-0026](docs/decisions/adr-0026-an-empty-answer-is-asked-again.md). The next free spec is 027. Forecasts, `gauge status` and the statusline are
parked: keep them working, and add nothing but what slice 026-04 asks for.

## How to work here

The plan replaces the old jig workflow on this branch.

1. Take a slice that is `ready`. Read it, its `spec.md` and the decisions it touches.
2. Write a failing test for each criterion, see it fail for the right reason, then write the least code that passes it.
3. Run the tests and ruff. A result that you haven't seen is not a pass, and what can't be determined is reported as unknown.
4. A fresh agent that hasn't seen your reasoning reviews the change against the slice, at most twice.
5. Set the slice to `done`. If the slice was wrong or silent somewhere, say what you chose under `## Notes`. Never weaken a criterion quietly.
6. Commit in small steps, in conventional form with a scope, and push to `v1-lean`.

If the work goes against a decision that is kept, stop, and write the replacement you propose with `status: proposed`. Only the owner accepts it, or the coordinator within the plan. New decisions
start at 0027; old files are not edited.

**No old workflow here:** no `Jig-*` trailers, no `jig check`, no `jig teeth`. `.claude/settings.json` still turns on the `jig-v3` plugin. Where its messages ask for
trailers or a check, this file counts. If a hook refuses something, don't work around it: tell the owner.

**Not allowed:** changing another branch, tagging, releasing, force-pushing, getting past a failed check or a branch rule, and committing real session logs,
prompts, costs, secrets or paths from someone's computer.

## hopper and servo work here too

`servo.json` and `hopper.json` on `v1-lean` hold the rules, and `.github/workflows/servo.yml` runs servo, pinned to one commit, on each pull request to this branch.
`HOPPER_BRANCH=v1-lean hopper run` builds the first slice that is `ready` and names its tests in `acceptance/`. The owner merges.
A worker of hopper has no network, so it uses the programs in `.venv/bin/` that `servo.json` names, not `uvx`. It doesn't push: hopper does.
The files under `owner_files` are the owner's: a worker's pull request may not change them.


## Tests

```bash
python3 -m pytest -q                              # under a minute
uvx ruff@0.15.17 check .                          # style
python3 scripts/validate_manifests.py
python3 scripts/build_host_packages.py --check    # after a change in gauge/ or skills/, run it without --check first
```

Python 3.9 has to work, with only the standard library. Pushing to this branch runs nothing on GitHub, so run the tests yourself.
