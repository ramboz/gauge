---
status: done
release: gauge-v1
---

# 017: Python ground: skeleton, jig v3, CI

> Drafted 2026-12-17 on `v1-poc` from the owner's decisions relayed that day. Only the owner marks it `ready`.

## Problem

gauge is a Node dashboard carrying jig v2 machinery, and one of its tests fails. The new
gauge is Python ([ADR-0020](../../decisions/adr-0020-python-stdlib-runtime.md)) and has no
UI of its own ([ADR-0021](../../decisions/adr-0021-host-is-the-ui.md)). It uses jig v3 as a
plugin, with CI like hopper's
([ADR-0023](../../decisions/adr-0023-jig-v3-plugin-and-sibling-tooling.md)). Nothing can be
built on it until that ground exists.

## In scope

- A Python 3.9+ package `gauge/` with a `gauge` CLI entry, pytest and ruff.
- Deleting the Node runtime, tests and HTML, and the v2 scaffold. Both stay in `main`'s
  history.
- jig v3 as an installed plugin, as in hopper `fb21d40`.
- Mapping the old specs so `jig lint` passes.
- Rewriting `docs/conventions.md` for Python and jig v3 (owner-approved, 2026-12-17).
- CI copied from hopper `main` at `6df464c`.

## Not in scope

- Any adapter or report (specs 018–021).
- Host packages and release (spec 021).
- Editing closed ADRs, or the text of closed specs beyond their `status:` line.

## Slices

- [017-01: Python skeleton replaces the Node runtime](slice-01-skeleton.md)
- [017-02: jig v3 as a plugin; v2 scaffold retired](slice-02-jig-v3.md)
- [017-03: CI and commit-title gate](slice-03-ci.md)

## Deviation log

- **017-02 AC 4:** two slices had no numbered acceptance criteria, so `jig lint` failed
  with `LINT_NO_ACS`:
  - `003-03`, which is also a mapped file;
  - `012-01`, which was already `done`.
  Each got one placeholder item at the end, as jig's `adopt` skill prescribes. The note
  says the AC was added at adoption, and the earlier text is unchanged. Without it, AC 4's
  "`jig lint` exits 0" can't hold. **Accepted by the owner on 2026-12-17** ("Accept the
  placeholders"), relayed by the coordinating session.
- **017-02 AC 3:** `.servo/install.json` and `.servo/refinement-todo.md` are servo v0
  scaffold, not jig v2. They are left in place: the AC doesn't name them, and servo v1
  owns its own setup.
