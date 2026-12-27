---
status: ready
tests: acceptance/test_026_04.py
needs: 026-03
---

# 026-04: Say in `gauge status` and the statusline that hopper's cost isn't in them

Both are parked and get nothing new but these words. Today `gauge status` can say "Nothing open." while pull requests from hopper wait for the owner.

"The line of 026-03" is the one that `gauge spend` shows for a project, without `--since`.

## Acceptance Criteria

1. `gauge status` has the line of 026-03 in its warnings, word for word, for each project that it shows, after the warnings of today. With `--project acme/shop` only for that one. It is there too if the spending can't be read.
2. If the list under "## Attention" is empty and at least one project shown has such a line, this stands there instead of `Nothing open.`:

   ```text
   Nothing open in the release plans. What hopper built, what waits for you and what is stuck: `gauge report`, in the project's folder.
   ```

   So it is too if the line says that hopper's log can't be opened. `attention` in `--json` stays `[]`. If the list isn't empty, it stays as it is.
3. The statusline of a project that has such a line says ` · without hopper` right after the spending, and before ` · 90d` if that is there:
   - `gauge · acme/shop · claude $1.50 · without hopper`
   - `gauge · acme/shop · claude $1.50 · without hopper · 90d`
   - `gauge · acme/shop · no spend · without hopper`
   - `gauge · checkout-v2 1/2 · ⚪ unknown · claude $1.50 · without hopper`
4. Without such a line for a project, `gauge status` and `gauge statusline` print the same as today, to the byte. That holds also if a warning of today is about hopper v0: with a `.hopper/passes.jsonl` that can't be read, and
   no log of the lean hopper, Attention says `Nothing open.`
5. No amount, forecast or colour changes, and nothing else in `--json` than `warnings`.
6. The README names `· without hopper` in its section "Claude Code statusline".

## Where it ends

- The statusline doesn't say how much hopper cost, nor since when. The words are there also if all runs are older than its 90 days.
- A folder that isn't in the list still has no statusline.
- A line that is served from the cache is as old as the cache. It can lack the words for 15 minutes after hopper's first run.

## For the builder

- The code is in `gauge/status.py` (`build`, `markdown`) and `gauge/statusline.py` (`build`).
- `docs/architecture.md` lists what each command reads: add hopper's log for `gauge status` and `gauge statusline`.
- No test of today has to change.
