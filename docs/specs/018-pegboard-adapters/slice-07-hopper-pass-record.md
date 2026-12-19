---
status: ready
---

# 018-07: hopper's current pass record

hopper writes one line per pass today (hopper 001-03, `done`). Its publish step (hopper
001-04, `draft`) adds `publish`, `pr` and a `started` line just before the command runs.
The pass's closing line, `launched` or `launch-failed`, has the same run id. gauge would
count that pass twice, drop the new fields, and lose the slice of a run that was killed.

This changes 018-05 AC 1 ("one record per line") and what 019-01 AC 6 means by
"hopper-launched". The other criteria of both slices still hold.

## Acceptance Criteria

1. Each pass keeps `publish` and `pr` as hopper wrote them, and null when missing.
2. Older records read as they do today. `verdict` is kept when present and null when
   missing.
3. A `started` line followed by a later line with the same run id counts as one pass,
   reported as the later line, even when other passes' lines sit between them. The run id
   is the field, or the one in the command (018-05 AC 2).
4. A `started` line with no later line for its run id is one pass, reported as `started`.
5. Lines with no run id are never merged, and neither are two lines when the earlier one
   isn't `started`.
6. `gauge spend`: a run whose only line is `started` is hopper-launched, as a `launched`
   one is. Its sessions get the pass's slice when the servo goal isn't a slice, and a
   guessed activity becomes `implement`. A run with both lines gives the same records and
   totals as one with only the `launched` line.
7. `gauge status`: a servo run whose goal isn't a slice is tied to its slice through a
   `started` pass too. A run with both lines gives one attention reason, not two.
8. `publish` and `pr` appear in no report: the `--json` and `--md` output of `spend` and
   `status` gains no field or section.
9. The fixture's launched pass follows the current record (two lines, `publish`, `pr`, no
   `verdict`), and 018-05 AC 4 still holds on it: 2 passes, 1 `launched`, 1
   `claimed-elsewhere`.
