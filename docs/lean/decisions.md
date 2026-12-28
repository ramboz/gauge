# Decisions, and which of them hold

Every decision, one line each. The files are in [docs/decisions/](../decisions/) and are not edited. Where a file's
status says something else, this list counts for the lean version on this branch.

- **Kept**: holds for the lean version, under the same number.
- **Parked**: holds for code that stays as it is and gets nothing new.
- **Replaced**: another decision, or [the plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md), took its place.
- **No longer relevant**: it is about a part that gauge doesn't have any more.

New decisions continue the numbering from 0027. [0025](../decisions/adr-0025-report-from-hoppers-log-and-github.md) is the first of the lean version: `gauge report` reads hopper's log and GitHub. servo's two checks, which it names, also have new names since [spec 027](../specs/027-names-of-the-checks/spec.md).
[0026](../decisions/adr-0026-an-empty-answer-is-asked-again.md) replaces one point of it: gauge asks GitHub a second time if the first answer is empty.

## Kept

| Decision | What holds |
|---|---|
| 0019 The lens on spending and releases, in part | gauge only reads, and spending goes down to the slice. Its half on releases is parked. That the state of a slice is not gauge's job is replaced by 0025, for `gauge report` |
| 0020 Python 3.9, only the standard library | All of it |
| 0021 The host is the screen | JSON for tools, tables for people, a skill for each host, no web page |
| 0022 Spending comes from jig's `cost.py` | For `gauge spend`: a pinned copy, the hosts' own units, no prices, `unattributed`, and which evidence wins |
| 0023 jig as a plugin, ship like hopper, in part | Packages, CI and release tools as in hopper. Its workflow of jig v3 is replaced by the plan on this branch |

## Parked

They hold for the forecasts in `gauge status` and the statusline.

| Decision | What it is about |
|---|---|
| 0011 Where goals and deadlines come from | Set by hand, never read from a text. Its form is the registry's now |
| 0012 How much evidence a forecast needs | Otherwise `unknown` |
| 0013 The order of what needs attention | Fixed rules, with the reasons shown |
| 0018 A forecast without a date | By time window or by pace |

## Replaced

| Decision | By |
|---|---|
| 0001 Node without dependencies | 0020 |
| 0002 A history file in each project | 0003: gauge writes to no project |
| 0003 A portfolio product | 0017, then 0019 |
| 0004 A central history of observations | 0005 |
| 0009 A profile for the shape of each project | 0019 and 0023: gauge reads projects in jig's form, listed in the registry |
| 0017 A lens for managers | 0019 |

## No longer relevant

| Decision | Why |
|---|---|
| 0005 Keeping gauge's data and the projects apart | gauge keeps no data but a cache in the user's own folder |
| 0006 Two layers, for the current state and for history | It was about the store of observations, which is gone |
| 0007 Projects send their data to a central place | 0019 didn't take it over; there is no central place |
| 0008 Who may send data, and how old it may be | As 0007 |
| 0010 Reading documents that aren't in jig's form | It went with the Node version |
| 0014 Which leftover worktrees to show | It went with the Node version |
| 0015 Guessing the state of a worktree | As 0014 |
| 0016 Asking GitHub about a worktree's pull request | As 0014. `gauge report` asks GitHub too, but for hopper's pull requests |
| 0024 What servo's readiness judge cost | The lean servo has no such judge. It was planned in spec 023 and never built |

## Small decisions

From [lightweight-decisions.md](../decisions/lightweight-decisions.md). All of them were made for the Node version.

| Decision | What became of it |
|---|---|
| "needs a deadline set" in the attention list | No longer relevant: today's list has no such line |
| A forecast tolerates one spec more or less | No longer relevant: today's forecast goes by the slices finished |
| Playwright only in `.servo/design-eval/` | No longer relevant: that folder is gone |
| Numbers on a card as a 2×2 grid | No longer relevant: there are no cards |
| Five changes to the card, and a price for unknown models | No longer relevant; prices are ruled out by 0022 |
| Sessions in worktrees count for their project | Kept in effect: jig's `cost.py` does it |
| `costPaths` for projects that share a repo | No longer relevant: the registry has the folder of each project |
