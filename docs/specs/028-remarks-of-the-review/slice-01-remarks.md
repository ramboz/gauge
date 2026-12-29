---
status: ready
tests: acceptance/test_028_01.py
---

# 028-01: `gauge report` shows the remarks of servo's review

## Acceptance Criteria

1. **Each remark of the last review stands under its merged slice,** in a line of its own that starts with `remark: `, in servo's order, after the line that says who merged it and before the
   one with the tries and cost. It isn't cut. A slice in another state shows none.
2. **Only the last review of the pull request counts,** also if it has no remarks and an earlier one had some. A record without `remarks`, as an older servo wrote it, has none.
3. **Only what servo itself would count is a review:** a comment that starts with the record, and whose author is one of the `owners` in `servo.json` on the pull request's target branch,
   whatever the case of the letters. That file is read from `origin/<target branch>` in the clone. Any other comment, and a record that can't be read, is passed over without a word.
4. **What can't be known is said** under "Not known", with the number of the slice, and no remark is shown for it:
   - a comment looks like a review, but there is no `servo.json` to say whose count, or it can't be read,
   - `gh` gave 100 comments, so that the last review may be missing.
5. **`--json` has `remarks` for each slice:** the list, which is empty if the last review had none. It is `null` if the slice isn't merged, if no review was found, or if it isn't known.
6. **A remark is printed as plain text on one line.** Control characters become spaces, as in the rest of the report. In `--json` it is as servo wrote it.
7. **GitHub is asked as often as before:** the call for the pull requests has two more fields, `comments` and `baseRefName`, and is the same otherwise.
8. **The skill names the remarks:** that `report` shows them for what is merged, and that the user hears of them when they ask what was built. The README has the line `remark: `, says where it comes from, and names the field `remarks` of `--json`.

## Notes
