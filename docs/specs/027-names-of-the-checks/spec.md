---
status: ready
---

# Spec 027: servo's checks under their new names

## Why

servo's two results get names that say what is checked: `servo-tests-and-rules` in place of `servo`, and `servo-code-review` in place of `servo-review`
([servo ADR-0057](https://github.com/ramboz/servo/blob/v1-lean/docs/decisions/adr-0057-names-that-say-what-is-checked.md)). `gauge report` finds them by name. Without this, it would say that they didn't run.

## Slices

1. [027-01](slice-01-both-names.md): `gauge report` knows both.

## What doesn't count

- A slice whose pull request has just been opened: the report goes on saying "waits for the check `servo`". It comes from hopper's log, which doesn't know the name.
- A pull request with one old and one new name, as after a change in between: each is shown under the name it has.
- One with both names of the same check: the newest counts, and the other isn't shown.
