---
status: draft
---

# 022-02: Set-up docs and skill note

## Acceptance Criteria

1. The README has a "Claude Code statusline" section. It shows the `statusLine` block
   to add to `~/.claude/settings.json`, using `"type": "command"` and the installed
   `gauge statusline` command. It says the user adds the block, because a plugin cannot
   set a statusline.
2. The section names the window (AC 5 of 022-01) and says the line is computed live, so
   a slow machine may show it late.
3. When asked how to set up the statusline, the `gauge` skill shows the same snippet and
   never edits `settings.json` itself. The Claude Code host package includes this, and
   `build_host_packages.py --check` passes.
4. `docs/refinement-todo.md` records the speed follow-up with a trigger. The follow-up:
   cache closed periods (git history by commit, spend by finished day) so they are not
   reprocessed, and reconsider a background refresh if the line is slow on a real
   machine.
