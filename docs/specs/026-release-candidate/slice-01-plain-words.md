---
status: done
tests: acceptance/test_026_01.py
---

# 026-01: Plain words for `--since` and for a missing log

Only what `gauge report` says changes, and which values `--since` takes. hopper's log is in one clone of the project, so another clone on the same computer doesn't have it.

## Acceptance Criteria

1. `gauge report --since` takes two forms: `YYYY-MM-DD`, and `YYYY-MM-DDTHH:MM` in 24 hours, each in local time, with a day and time of the calendar. `2026-03-01`, `2026-03-01T00:00` and
   `2026-03-01T18:30` work as today.
2. Any other value ends with exit code 2 and nothing on stdout, and the last line on stderr is exactly this, with the value in it:

   ```text
   gauge report: error: argument --since: must be YYYY-MM-DD or YYYY-MM-DDTHH:MM, in local time, not 'yesterday'
   ```

   So for `yesterday`, an empty value (`not ''`), `2026-13-01`, `2026-02-30`, `2026-3-1`, `20260301`, `2026-W10-1`, `2026-03-01T18`, `2026-03-01T24:00`, `2026-03-01T18:60`,
   `2026-03-01T18:30:00`, `2026-03-01T18:30Z`, `2026-03-01 18:30`, and `2026-03-01` with a space before or after it. It is so on Python 3.9 as on later ones. Digits are `0` to `9`.
3. Without a log, but with an answer from GitHub, the report has this under "Not known", also in `not_known` of `--json`, and still exits 0:

   ```text
   there is no log of hopper in this clone (hopper keeps it in the clone where it runs), so tries and costs aren't known
   ```

4. Without a log and without an answer from GitHub, gauge exits 2 with nothing on stdout, and says on stderr:

   ```text
   gauge: there is no log of hopper in this clone (hopper keeps it in the clone where it runs), and GitHub doesn't answer: <the reason, as today>
   ```

5. If there is a log, but not of a slice that GitHub shows, the line for it is `002-01: not in this clone's log, so its tries and cost aren't known`.
6. A log that is there and can't be opened reads as today: `hopper's log can't be opened: Is a directory`.
7. In the README, the entry about the log under "Honest limits" starts with `**hopper's log is in the clone it ran in.**`. "hopper's log on this computer" is nowhere in it any more.

## Where it ends

- What the report says of a slice that hopper logged as claimed by another computer (`lost`) stays, though that can be another clone too.
- gauge doesn't look for the log in other folders.
- An hour that the clocks skip or repeat, such as `2026-03-29T02:30` in Berlin, is taken as Python takes it.

## For the builder

- In `test/test_report.py`, `test_a_pull_request_that_the_log_doesnt_know` pins the old words of criterion 5. Change it to the new ones.
- The code is in `gauge/cli.py` (`_since`) and `gauge/report.py` (`build`).

## Notes

- `--since` is checked against the two forms before `strptime` reads it, as `fromisoformat` takes more, and more on a later Python. A day at the calendar's end
  is converted twice, as the report does, so that it is refused here and not with a traceback later.
- The README's first line under the example of `gauge report` said "hopper's log on this computer" too, and now says "in this clone".
