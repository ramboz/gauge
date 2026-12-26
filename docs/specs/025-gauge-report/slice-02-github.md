---
status: done
---

# 025-02: What became of it on GitHub

## Acceptance Criteria

1. gauge asks once, with `gh pr list`, for the pull requests from `hopper/<slice>` branches of the project's `origin`. It uses no command of `gh` that writes. Pull
   requests from a fork don't count, whatever their branch is called.
2. GitHub counts where it says something else than the log: a pull request that the log has as ready and that is merged on GitHub is merged, with by whom and when. If
   hopper merged it, it says so.
3. A draft is `open`, one that is ready for review is `waiting`, one with the label `decision` is `waiting` for that decision, one with the label `stuck` is `stuck`
   unless it is ready for review with both checks passed, and one that was closed is `closed`. Each has its address. The log's own `stuck` or `stopped` counts only when
   the pull request isn't known, as the owner may have repaired it.
4. An open pull request shows the results of `servo` and `servo-review`: passed, failed, no verdict, pending or not run. If one hasn't passed, the report doesn't ask the owner to merge.
5. A pull request from before the slice's last claim is an earlier attempt and doesn't count.
6. A pull request that the log doesn't know is shown too, with tries and cost as not known. The same for a slice that another computer claimed first, or that has a newer
   pull request than the one in the log. If this computer had runs of its own for it, their cost is shown as "at least". The sum of all reads "at least" too.
7. Without `gh`, a login or a network, or if its answer can't be read, the report is made from the log and says that and why. States from the log alone are marked so. It exits 0.
8. If there is neither a log nor an answer from GitHub, gauge says so and exits 2. With GitHub alone, it says that there is no log.
9. The README, the vision, the architecture page, `AGENTS.md`, the skill and the manifests name `gauge report`, and the packages in `hosts/` are rebuilt.

## Notes

- **By whom (2).** hopper merges with the owner's login, so GitHub names the owner either way. The log's `merged` alone doesn't tell either: a later run of hopper also
  writes it when somebody else has merged. It was hopper if the slice was `reviewed` just before, and the two times are at most two minutes apart. Without GitHub the
  report names nobody.
- **A merged decision** isn't a built slice. Its state is `merged`, `decision` is true, and the text says "only a proposed decision". After it, and after a closed
  pull request, the report says to delete the branch, as hopper doesn't start a slice while its branch exists.
- **Which pull requests (1)** is a search of GitHub for branches that start with `hopper/`, at most 200. A new one may take a moment to be found. The report then says
  that GitHub doesn't show it.
- **The check `servo` (4)** is the last one of that name on the last commit, as an edit of the pull request starts it again. One that is queued counts as the last,
  though GitHub gives it no time yet.
- `scripts/build_release_zip.py` compares the list of commands in `gauge --help`, so it names `report` too.
