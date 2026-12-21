---
status: draft
---

# 023-02: Report judge calls that could not be attributed

## Acceptance Criteria

1. **JSON:** the `claude` section of `gauge spend --json` gains `judge_calls`:
   `{"attributed": n, "not_in_logs": n, "no_session_id": n}`. It counts the judge runs
   whose `judge` entry `at` falls in the report's window (`--since`) and, with
   `--project`, whose ledger is that project's. A run settled with `spent: 0` (the host
   never started, so there is no log) is not counted.
   - `attributed`: the session id matches at least one spend record or unpriced
     session.
   - `not_in_logs`: the run has a session id that matches neither.
   - `no_session_id`: the run has no session id.
2. **Unknown, never zero:** no amount is shown for `not_in_logs` or `no_session_id`
   runs. They are counts only, never 0 USD and never the ledger's `spent` or
   `reserved`.
3. **Markdown:** `gauge spend --md` prints one line under the Claude section when
   `not_in_logs` or `no_session_id` is above 0. The line says those judge calls are not
   in the report, or are in `unattributed`, and gives their counts. When both are 0 it
   prints nothing new.
4. **Other hosts and filters:** `--host copilot` or `--host codex` shows no
   `judge_calls`. A project with no servo ledger shows all three counts at 0.
5. **Existing output:** with no judge entries in any ledger, `gauge spend --md` output
   is unchanged. The JSON differs only by `judge_calls` with every count at 0.
6. The `gauge` skill's description of the spend report mentions `judge_calls`, and
   `build_host_packages.py --check` passes.
