---
status: draft
---

# 021-01: `gauge` skill and host packages

## Acceptance Criteria

1. **The skill** (one source, `skills/gauge/SKILL.md`):
   - It runs `gauge status --md`, or `gauge spend --md` with dimensions taken from the
     request.
   - It shows the output unchanged, followed by at most three sentences of reading.
   - It never invents numbers. On exit 2 it shows the message and stops.
2. **Packages:** `python3 scripts/build_host_packages.py` writes:
   - `hosts/claude` (`.claude-plugin/plugin.json`);
   - `hosts/codex/plugins/gauge` (`.codex-plugin/plugin.json`);
   - `hosts/copilot` (`.plugin/plugin.json`).
   Each holds the `gauge` package, a `gauge` CLI entry, the skill and LICENSE, and
   nothing from jig, servo or hopper.
3. The root marketplace and manifest files point at those packages, laid out as in
   hopper.
4. **Drift guard:**
   - Running the build twice gives byte-identical output.
   - `--check` exits 0 when the packages match the source.
   - `--check` exits 1, naming the file, when either side was changed alone.
5. `scripts/validate_manifests.py` exits 0 on the committed manifests. It exits 1,
   naming the file and field, on a missing field, bad JSON, or `plugin.json` versions
   that disagree.
6. In each package, the CLI entry runs `gauge --help` with exit 0 from a temporary copy
   outside the repository.
7. CI (017-03) also runs `validate_manifests.py` and `build_host_packages.py --check`.
