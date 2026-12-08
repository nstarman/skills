# Step 13 in detail

The six checks in [SKILL.md](../SKILL.md) step 13, with the setup and the traps. They are not
optional: every blocking defect found while wiring the first repositories surfaced here or in CI, and
none of them was visible by reading.

## Set the verification clone up first

`git clone` installs **no** hooks, so without this, checks 2 and 3 pass without testing anything.

- Run the hook runner's `install` in the clone, and set `user.name` / `user.email` if the clone does
  not inherit them. A clone also inherits the global signing config, and where that signs through an
  agent (1Password, say) the test commits fail with a signing error that looks like a hook fault:
  `git config commit.gpgsign false` in the clone only.
- To check a commit-message convention by hand, the commitizen executable is `cz` (`uvx --from
  commitizen cz check ...`), not `commitizen`; a harness that reads any failure as "rejected" will
  report every subject rejected.
- Do not register the merge driver by hand. Make a commit that runs the hook and confirm it
  registered itself (`git config merge.graphify.driver`), which is step 7's check.
- Check 4 needs a clone taken **after** step 9's amend, ideally of the pushed branch, since a step-8
  clone has no graph in it and fails with an alarming and meaningless "graph file not found".

## Which platform to verify on

The hook rebuilds only on Linux, so checks 1 to 3 have to run on Linux (a machine, a VM, or a container
in which you clone the repository rather than mounting it from the host). On macOS or Windows:

- **Check 1** still shows the build is reproducible on that platform, which catches a scope still
  coming from the cache and an incremental rebuild. It does not show that the committed graph is the
  Linux form.
- **Checks 2 and 3** pass for the wrong reason. The hook skips, so the deletion commit leaves the graph
  unchanged and the two merged branches never touched `graph.json`, so nothing conflicts with or
  without the driver. What to confirm on such a platform is the skip itself: `prek run -v
  graphify-update` prints "skipped on this platform", leaves `graph.json` alone, and still registers
  the merge driver (`git config merge.graphify.driver`).
- **Check 4** runs anywhere.
- **Check 6** is where a graph built off Linux gets replaced: dispatch the drift workflow right after
  the merge and merge the pull request it opens.

## One fresh clone per check

Each check changes the clone: a deletion commit rewrites the graph, a merge leaves a merge commit, a
perturbation rewrites `graph.json`. Reusing one clone makes a later check start from the earlier one's
leftovers; a recommit after an earlier check left a rebuilt graph in the working tree then fails the
hook a second time and looks like a hook fault. Take a new clone of the pushed branch for each, and
`reset --hard` to the starting commit between the two probes of check 3.

Check 3's no-driver merge needs the **pre-merge** commits: after merging branch X with Y, `X` is the
merge commit, and merging `Y` into it reports "Already up to date". Note both SHAs first.

## Check 2: a commit that deletes code

Remove a module and commit. The graph must shrink in that same commit. If the hook reports "no files to
check", `always_run: true` is missing from step 6. In practice the rebuild writes the smaller graph
without complaint, despite the flag that exists for refusing to; if it ever does refuse,
`GRAPHIFY_FORCE=1` is the way through.

## Check 3: a merge of two branches that both changed code

Branch twice from one commit, change different files, commit both, merge. There must be no conflict in
`graph.json`.

To see that the driver is what did it, try the same merge in a clone without it registered: that one
conflicts. Remove the driver with `git config --remove-section merge.graphify`, **after** the probe
commits and just before the merge, because a hook that registers the driver re-registers it on every
commit. Unsetting only `.driver` leaves the `.name` key, and git then dies with "custom merge driver
graphify lacks command line" instead of conflicting.

The probe edits go through the repository's hooks, so they must pass its linter (an unannotated
`def probe(): ...` failed `ANN202`), and `pre-commit install` takes no `-q`.

## Check 5: the repository-wide check job

Run whatever CI job runs every hook over every file, or run it locally the way CI does. It must not
rebuild the graph. This is the check that passes on your machine and fails in CI. A repository with no
hook runner and no lint job has no such job: confirm nothing collects `graph.json`, and move on.

## Check 6: the drift workflow, after the merge

GitHub exposes `workflow_dispatch` only for workflows already on the default branch, so `gh workflow
run` cannot reach it from your branch. Dispatch it once it is merged. It should finish green, and
either open no pull request or, if the committed graph was built off Linux, open one that replaces it
with the Linux build. Merge that one. It may
also open one that brings the graph up to date with commits that landed after your merge on a
platform where the hook does not rebuild; that is the job working.
