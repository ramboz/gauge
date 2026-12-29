# gauge: guide for agents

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
| [The plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md), in jig | What must stay in all four tools, and what may come next. If a page here says something else, the plan counts |
| [The status](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/status.md), in jig | What is released, what was shown, and what is missing |
| [docs/architecture.md](docs/architecture.md) | The commands, the modules, what the older commands don't see |
| [docs/conventions.md](docs/conventions.md) | Rules for the product, the code and the data. Only the owner changes it |
| [docs/lean/decisions.md](docs/lean/decisions.md) | Which decisions hold |

These, the [README](README.md) and the [vision](docs/product-vision.md) say what is true now. `docs/specs/`, `docs/bugs/`, `docs/research/` and `docs/releases/` are records of earlier work:
don't follow them, and don't correct them. What still reads `draft` there was never built, and isn't open work.

## What to work on

[Spec 028](docs/specs/028-remarks-of-the-review/spec.md): the remarks of servo's review in `gauge report`. The next plan after it is spec 029: numbers up to 028 are used, also those of plans that were deleted. New decisions start at 0027.
Forecasts, `gauge status` and the statusline are parked: keep them working, and add nothing.

The betas are released from the branch `v1-lean`. [`gauge report`](docs/specs/025-gauge-report/spec.md) rests on [ADR-0025](docs/decisions/adr-0025-report-from-hoppers-log-and-github.md) and
[ADR-0026](docs/decisions/adr-0026-an-empty-answer-is-asked-again.md).

## How to work here

A small request is built directly. Large work, or what the owner wants planned, gets a plan first.

1. Take a slice that is `ready`. Read it, its `spec.md` and the decisions it touches.
2. Write a failing test for each criterion, see it fail for the right reason, then write the least code that passes it.
3. Run the tests and ruff. A result that you haven't seen is not a pass, and what can't be determined is reported as unknown.
4. A fresh agent that hasn't seen your reasoning reviews the change against the slice, at most twice.
5. Set the slice to `done`. If the slice was wrong or silent somewhere, say what you chose under `## Notes`. Never weaken a criterion quietly.
6. Commit in small steps, in conventional form with a scope. Branch from `v1-lean` and open the pull request to it: `main` has an older gauge.

If the work goes against a decision that is kept, stop, and write the replacement you propose with `status: proposed`. Only the owner accepts it.
Old files are not edited.

`.claude/settings.json` still turns on an older jig, the `jig-v3` plugin. Where its messages ask for trailers, `jig check` or `jig teeth`, this file counts. If a hook refuses something, don't work around it: tell the owner.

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
