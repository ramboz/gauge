---
status: done
---

# 025-01: What the log says, and what it cost

## Acceptance Criteria

1. `gauge report` works in any folder of a project, also in a linked worktree, and needs no list of projects. Outside a git repository it says so and exits 2.
2. Each slice in the log has a state from the table in [the spec](spec.md), as its lines since the last claim say. A stuck or held-up one has its reason, one
   that is waiting or stuck has what the owner can do.
3. A slice has its number of tries and its cost, for the builder's tries and the reviews apart. Below is the sum of all slices, split the same way. A worker that
   never began (`void`) is not a try: the slice stays where it was, with its reason, and the report says that the last worker didn't start.
4. A run without a cost is never shown as $0 and never left out: the amount reads "at least $1.20", with how many runs aren't known, and the cap that hopper counts
   for them, named as a cap. If no cost is known at all, it reads "not known". This holds for a run that has only its `start`, or an `end` without a cost.
5. A run without an `end`, with no later line of its slice and before its `until`, is "still running". Later it was "cut off".
6. Unknown keys change nothing. Lines that can't be read, and lines of an unknown kind, are counted and shown, and the report is made from the rest. If such a line
   may have held a cost, the sum reads "at least".
7. `--since` counts the runs that started since then. It shows the slices with something new since then, and all that aren't merged or closed, however old. It says
   how many runs started earlier and aren't counted.
8. `--json` has the same as data. What isn't known is `null` there, never `0`.
9. Nothing in the project's folder or its `.git` changes, and the report has no path of this computer that gauge itself adds, such as a worker's folder.
10. Control characters in a reason don't reach the terminal.
11. If the last line of the log says that a whole run ended early (`ended`, which names no slice), the report says when and why at the top. Any later line of a slice
    shows hopper at work again, and then it isn't shown.

## Notes

- **Tries (3)** are all that were paid for, also those from before a slice was given up and claimed again. `hopper status` counts since the last claim.
- **A run whose `start` line is torn (4)** has a cost but no job. It is shown as "tries or reviews" and is in the sum.
- **`--since` (7)** goes by when a run started, and a run that crosses the moment belongs to the time before it.
- **A slice that is stuck without a pull request** stays stuck in the report after its branch is deleted, until hopper claims it again. The log doesn't say that a
  branch is gone.
- **An early end (11)** is shown however old it is, also with `--since`, as nothing has been built since. After `kill -9` hopper can't log one. A later run that finds
  nothing to do logs nothing, so the line stays.
- **A slice that the log has as `closed`** is closed. The time is when hopper saw it.
- **An unknown kind of line (6)** may have held a cost if it has a `cost`, a `run` or a `cap`.
- A reason is cut after 400 characters in the text. `--json` has all of it.
