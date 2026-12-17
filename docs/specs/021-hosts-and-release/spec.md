---
status: draft
release: gauge-v1
---

# 021: On every host: skills, packages and release

> Drafted 2026-12-17 on `v1-poc` from the owner's decisions relayed that day. Only the owner marks it `ready`.

## Problem

The host is gauge's UI ([ADR-0021](../../decisions/adr-0021-host-is-the-ui.md)). The owner
wants three hosts from the first release, shipped the way hopper and servo ship.

## In scope

- One `gauge` skill per host: Claude Code, Codex and GitHub Copilot CLI.
- **Packaging:**
  - committed host packages generated from one source, with a `--check` drift guard;
  - manifest validation;
  - release-please, with one smoke-tested zip per host.
- Copied from hopper `main` at `6df464c` (`scripts/`, `.github/`), with the names
  changed.

## Not in scope

- A Claude Code statusline item. The owner wants it later; it is recorded in the
  release plan's Defer list.
- Creating a tag or release by hand.

## Slices

- [021-01: `gauge` skill and host packages](slice-01-skill-packages.md)
- [021-02: Release with release-please and per-host zips](slice-02-release.md)
