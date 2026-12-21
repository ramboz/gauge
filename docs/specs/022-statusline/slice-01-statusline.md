---
status: ready
---

# 022-01: `gauge statusline` prints the current release's health

## Acceptance Criteria

1. **Input:** `gauge statusline` reads one JSON object on stdin, in the shape Claude Code
   sends. It uses `workspace.project_dir`, falling back to `cwd`, to find the registered
   project whose `path` contains that folder.
2. **Choosing the release:**
   - If the current branch is a hopper claim branch (`hopper/NNN-MM`), the release is the
     one named by that slice's spec `release:`.
   - Otherwise, if the project has exactly one open release with slices, it is that
     release.
   - Otherwise, gauge prints the project line (AC 4).
3. **Release line:** a single line of the form
   `gauge · <release> <done>/<total> · <RAG> <forecast> · <host> <amount>`:
   - `<RAG>` is one character per colour, with plain-text fallbacks under `NO_COLOR`.
   - `<forecast>` is the tier from spec 020, or `unknown`.
   - Spend shows each host in its own unit, joined by ` + `. A host with nothing
     recorded is left out, and when none has anything the field reads `no spend`.
4. **Project line,** when no single release applies:
   `gauge · <owner/name> · <host> <amount>`. This is the project's spend in the window.
5. **Window:**
   - History and spend start at the later of the release's first `release:` link and
     90 days before today.
   - When the cap cuts off earlier history or spend, the line ends with ` · 90d`.
   - Nothing older than the window is read from git or passed to `cost.py` (`--since`).
6. **Never blank, never zero:**
   - A folder outside every registered project prints nothing and exits 0.
   - A forecast without evidence reads `unknown`.
   - Spend that `cost.py` can't give, because it is missing or failing, reads `spend ?`.
     The command still exits 0 and prints the rest of the line.
7. **Read-only:** it writes no files, and like the other commands it touches no source
   repository, ledger or pass file.
8. **Bad input:**
   - Empty or invalid JSON on stdin prints nothing and exits 0.
   - It never prints a traceback.
9. `gauge status` and `gauge spend` output is unchanged. The `--help` command list
   gains `statusline`, and the checks that pin it (two in `test_skeleton.py`, one in
   `test_host_packages.py`, and the release zip smoke test) list it too.
