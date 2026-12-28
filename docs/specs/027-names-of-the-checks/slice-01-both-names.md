---
status: done
tests: acceptance/test_027_01.py
---

# 027-01: `gauge report` knows both names of servo's checks

## Acceptance Criteria

1. **`servo-tests-and-rules`, a check run, counts as `servo` does, and `servo-code-review`, a commit status, as `servo-review` does.** A slice whose two checks passed under the new names is ready for review.
2. **The text shows the name that GitHub has:** `servo-tests-and-rules passed, servo-code-review passed`.
3. **`--json` keeps its keys,** `servo` and `servo-review` in `checks`, so that scripts go on working.
4. **They are no "other checks".** A name that only looks like one is: a commit status `servo-tests-and-rules`, or a check run `servo-code-review`.
5. **If one check is there under both names, the newest counts.**
6. **One that isn't there is shown under the new name if the other of the two has its new name,** and under the old one otherwise.

## Notes

- The names from GitHub are only in the text. `--json` has no field for them, as 026-05 fixed its fields.
