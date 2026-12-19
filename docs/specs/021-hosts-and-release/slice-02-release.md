---
status: done
---

# 021-02: Release with release-please and per-host zips

## Acceptance Criteria

1. `.github/release-please-config.json` uses:
   - `release-type: simple`;
   - a `v` in the tag and no component;
   - hopper's changelog sections;
   - `extra-files` that bump every committed `plugin.json` version.
2. `.github/.release-please-manifest.json` and the config make the first proposed release
   `v1.0.0-beta.1`, published as a GitHub pre-release, as servo v1's first release was
   (owner decision, 2026-12-17). gauge's earlier `0.2.0` was never released. AC 3's
   `--version` accepts that pre-release form.
3. `python3 scripts/build_release_zip.py --host <claude|codex|copilot> --version X.Y.Z`
   writes `dist/gauge-<host>-vX.Y.Z.zip`.
   - It exits 2 for an unknown host.
   - It exits 2 for a version that doesn't match `plugin.json`.
4. `--smoke-test <zip>` extracts the zip, checks its manifest, and runs `gauge --help`.
   - It exits non-zero if any step fails.
   - Tests cover a good zip and one missing its manifest.
5. `.github/workflows/release.yml` runs release-please on pushes to `main`. When a
   release is created, it builds, smoke-tests and uploads the three zips.
6. Nothing in this slice creates a tag or release by hand.
7. The first changelog covers only v1's commits (owner decision, 2026-12-18: "changelog:
   start at v1"). The config's top-level `bootstrap-sha` is the main commit `v1-poc`
   branched from. A test checks it is an ancestor of HEAD and not HEAD, skipping only
   when that commit is not in the checkout (as in a depth-1 clone).
