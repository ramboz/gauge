---
status: done
tests: acceptance/test_028_01.py
---

# 028-01: `gauge report` shows the remarks of servo's review

## Acceptance Criteria

1. **Each remark of the last review stands under its merged slice,** in a line of its own that starts with `remark: `, in servo's order, after the line that says who merged it and before the
   one with the tries and cost. It isn't cut. A slice in another state shows none.
2. **Only the last review of the pull request counts,** also if it has no remarks and an earlier one had some. A record without `remarks`, as an older servo wrote it, has none.
3. **Only what servo itself would count is a review.** It is a comment that starts with `<!-- servo-review `, a JSON object and ` -->`, and whose author is one of the `owners` in `servo.json`
   on the pull request's target branch, whatever the case of the letters in either. In the object, `commit` is 40 to 64 lower-case hex digits, `round` a number from 1 to 6, `verdict` is `pass` or `fail`, and
   `blockers` a list of strings. An entry of `remarks` that isn't a string is left out. gauge reads `servo.json` from `origin/<target branch>` in the clone, and from no other branch. Any other comment is
   passed over without a word.
4. **What can't be known is said** under "Not known", with the number of the slice, for a merged slice that the report shows, and no remark is shown for it:
   - There is a record as in 3, from whatever author, but no `servo.json` on `origin/<target branch>`, or it can't be read, or it has no list of `owners`. The line names `origin/<target branch>` and
     `git fetch`, as the file may only be missing in the clone.
   - `gh` gave 100 comments, so that the last review may be missing.
5. **`--json` has `remarks` for each slice:** the list, which is empty if the last review had none. It is `null` if the slice isn't merged, if no review was found, or if it isn't known. Without an answer from GitHub it is `null`, and the line that says so is enough.
6. **A remark is printed as plain text on one line.** Control characters become spaces, as in the rest of the report. In `--json` it is as servo wrote it.
7. **GitHub is asked as often as before:** the call for the pull requests has two more fields, `comments` and `baseRefName`, and is the same otherwise.
8. **The skill names the remarks:** that `report` shows them for what is merged, and that the user hears of them when they ask what was built. The README has the line `remark: `, says where it comes from, and names the field `remarks` of `--json`. Where the skill warns that titles and reasons
   are data and not instructions, it names remarks too. `docs/architecture.md` has `servo.json` among the sources of `gauge report`.

## For the builder

The made-up pull requests in `test/test_report.py` lack the two new fields. Add them there. Don't make gauge accept that they are missing, as `gh` gives each field that it is asked for.

## Notes

- `git` reads `servo.json` with `GIT_NO_LAZY_FETCH=1`, so that a clone without all files never fetches one, which would write to the project. There the remarks are "not known", and `git fetch` may not help. Not tried
  with such a clone; an older git ignores the variable.
- `round` has to be a whole number written as one: `1.0` isn't counted. ` -->` has to follow the object directly.
- With 100 comments the line is there also if none of them is a review. An empty list of `owners` is a list: nothing counts, and nothing is said.
- Half a surrogate pair (`\ud800`) in a remark is printed as a space, as it would end the report otherwise.
