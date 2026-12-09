# Steps 6, 8 and 9 in detail

The reasoning and traps behind three of the runbook's steps in [SKILL.md](../SKILL.md): the rebuild
hook, building the graph to commit, and getting the wiring and the graph into one commit. The steps
keep the instruction; this file keeps the why.

## Step 6: why the hook is shaped this way

`always_run: true` and `--force` are both load-bearing:

- **Without `always_run`, a commit that only deletes files does not rebuild the graph.** The runner
  passes only files that exist, so a deletion-only commit reports "no files to check" and skips,
  leaving the deleted code in the graph. `pass_filenames: false` does not help. The cost is one
  no-op rebuild on commits touching no code (~13s on a 5,000-node repository), and it makes any
  `exclude:` here inert.
- **Without `--force` the rebuild is incremental, and incremental drifts from full**: 5 stale nodes
  and 877 reclustered, measured. The committed graph then accumulates cruft and the weekly job,
  which does a full rebuild on a bare checkout, fires every week on a healthy repository.

Four more notes, since this is where the runbook leaves upstream's page:

- **The hook is committed, not installed per clone.** Upstream offers `graphify hook install` and a
  hand-written `.git/hooks/pre-commit`. Both are per clone, so they are missed by exactly the
  contributor who most needs them, and `graphify hook install` rebuilds *after* the commit, which
  leaves the refreshed graph uncommitted and is wrong when the graph is tracked.
- **Upstream's "skip when only the graph is staged" guard is gone**, deliberately: `always_run`
  overrides it. A second commit after staging the graph re-runs the rebuild, finds nothing to
  change and passes.
- **The entry is a `python -c` call, not `env PYTHONHASHSEED=0 …`**, because `env` is not on `PATH`
  on Windows. The same call registers the merge driver (step 7), so neither needs a per-clone step.
- **The hook does not stage the result.** Like a formatter, it rebuilds and fails; you
  `git add graphify-out/graph.json` and commit again. Say this in CONTRIBUTING (step 12) or every
  contributor meets it as a mystery.

## Step 8: building the graph to commit

**Linux, from a Mac.** Build it in a Linux container or VM: clone the repository *inside* it rather
than building on a folder shared from the host, then copy `graph.json` out. Without one, commit the
graph you built on your own machine as a stand-in, say so in the pull request, and dispatch the drift
workflow straight after the merge (check 6): its pull request replaces the stand-in with the Linux
build, and from then on only Linux writes the file.

**From a fresh clone.** Your own checkout almost certainly does not qualify: installing the package
writes `_version.py`, and that alone moved nearly half the nodes to different community ids on one
repository.

```bash
git clone --no-hardlinks <repo> /tmp/graph-build
cd /tmp/graph-build && git checkout <branch>
PYTHONHASHSEED=0 graphify update . --force
cp graphify-out/graph.json <your working tree>/graphify-out/graph.json
```

`--no-hardlinks` because cloning a local path shares the object store by default. The path is an
example, not an instruction: the clone must live **outside the repository tree**, since anything
inside it changes the graph you are building, and outside any directory the repository's own rules
claim, so check its `AGENTS.md` before using `/tmp` or a repo-relative `scratch/`. **Commit the
fresh-clone flavour**, not your checkout's: a plain checkout is what CI and the drift job reproduce,
and committing the built-tree flavour makes the drift job fire on every run.

**`update`, not `extract` plus `cluster-only`.** The two disagree, by about 90 nodes on a 5,000-node
repository (because `extract` deduplicates and `update` does not) and with a fifth of the nodes in a
different community. Commit the wrong one and the first contributor's first commit rewrites a fifth of
the graph for nothing. And don't reach for `--no-label`: it leaves communities named literally
`Community 0`, so `graphify explain "AbstractQuantity"` reports `Community: Community 213` where the
`update` path reports `Community: AbstractQuantity`.

**The check.** Clone fresh into another directory, check out this branch, and run the same command.
The two `graph.json` files must be byte-identical, which catches a scope still coming from the
untracked cache, an incremental rebuild, and a graph built in a dirty tree. Compare **clone against
clone**: a worktree build differs from a clone build in the single field `built_at_commit`, which
`cmp` reports as a difference and which looks like a fault but is not.

Make sure the check is not vacuous: with the graph already present and nothing changed, `update`
does not rewrite the file at all, so byte-identity is trivially true and proves nothing. Watch for
the `Rebuilt: N nodes, M edges` line (its absence means the file was never touched), or perturb the
graph first and confirm the rebuild restores its nodes and links
([reproducibility.md](reproducibility.md) has the snippet). A rebuild that does write also sets
`built_at_commit` to the current HEAD, so it differs from the committed graph in that one field even
when the graph is right.

Where the branch already carries a committed graph (a repeat of this check after step 9, or step 14),
**leave that `graph.json` in place** in the verification clone. Deleting `graphify-out/` first makes
the rebuild stamp the clone's HEAD, so the two files differ in that one field alone, with the same
size, nodes and edges, and the check reports a failure that is not one. Leaving the file in place is
also what the drift job does.

## Step 9: one commit

Before the first commit that carries the Markdown from steps 11 and 12, run the repository's Markdown
formatter over it: `prek run prettier --files AGENTS.md .github/CONTRIBUTING.md README.md` (the files
you edited, with `pre-commit` in place of `prek` where that is the runner). The blocks are wrapped at
100 columns, and a repository that runs prettier with `--prose-wrap=always` rewraps them at 80 and
fails the commit. Stage what the formatter changed.

- **Phase 1 runs the repository's whole hook set.** The first run installs every hook environment,
  which took more than two minutes and outran a two-minute tool timeout: run it in the background.
  On a repository with a formatter you did not anticipate it can fail once: the hook reformats a file
  you staged, you re-add and re-run.
- **The amend runs the whole hook set too**, type checkers included, so allow minutes the first time.
  It runs with the graph in the index, so the exclusions now match and the rebuild hook gets its first
  real test: does the hook agree with the clone-built graph? Use `SKIP=graphify-update` on the amend
  only if your checkout is built, and so cannot reproduce it. A later message-only amend after you
  have run the tests is the same case, so do message edits first.
- **Delete the generated version file last.** `uv run` (the hook runner, `pytest`) recreates it on
  every call, so remove it as the **last** step before the amend, after anything that runs through
  `uv run`.
- **`--no-verify` is not the answer**: it skips the rebuild hook too, which is the one you want to run.
