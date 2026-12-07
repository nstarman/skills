---
name: graphify-setup
description: >-
  Wire graphify (the code-knowledge-graph CLI, PyPI `graphifyy`) into a repository so the graph is
  committed, rebuilt on every commit, merged without conflicts, and found by both contributors and
  coding agents. Use when asked to add, set up, wire up or standardise graphify or a code graph /
  knowledge graph in a repository, to commit `graphify-out/graph.json`, to make a repository
  queryable by agents instead of grepped, or to make an existing graphify setup match the other
  repositories. Also use when a repository has `graphify-out/` but nothing in AGENTS.md,
  CONTRIBUTING.md or the docs says it is there, when a committed graph conflicts on merge or churns
  between contributors, or when a graph rebuild blocks a commit. Not for day-to-day graph queries:
  `graphify install` writes the vendor's own skill for that.
---

# Wire graphify into a repository

[graphify](https://github.com/Graphify-Labs/graphify) turns a repository into a queryable knowledge
graph with local tree-sitter parsing. This skill wires one repository so the graph is **committed**,
so every clone and every agent has it without a build step, and so the people and agents who should
use it are told it exists.

It does not teach graph queries: `graphify install` writes the vendor's own skill, and the only usage
text here is the rules block that goes into the wired repository, for agents arriving without it.

Follow the steps in order. The order is not cosmetic — the scope and the hook must exist *before*
the committed graph is built, or you commit one the hook immediately rewrites.

## What the finished wiring looks like

| | Where | What it does |
|---|---|---|
| 1 | `.gitignore`, `.gitattributes` | tracks `graphify-out/graph.json` and nothing else from that folder, and marks it generated |
| 2 | `.graphifyignore` | fixes what is indexed, so every rebuild anywhere produces the same graph |
| 3 | the repository's commit-check config | rebuilds the graph when code changes, on Linux only, pinned to one release |
| 4 | `.github/workflows/graphify.yml` | weekly, on Linux: opens a pull request if the graph drifted, which catches commits made where the hook does not rebuild |
| 5 | `<agent-guidance-file>`, `CONTRIBUTING.md`, `README.md`, docs | tells agents and humans the graph is there |

Five committed artefacts, plus one that **cannot** be committed: the merge driver, a per-clone
`git config` (step 7) that git refuses to take from a tracked file. The commit hook registers it on
every commit, so contributors run nothing. Don't hunt for it in the repository, and don't count it
when describing what the change adds.

This is the one profile, based on upstream's
[team-workflows guide](https://docs.graphify.com/guides/team-workflows); where the runbook departs
from that page, the step says why.

## Conventions

`<version>` is the pinned `graphifyy` release, `<default-branch>` the default branch, and
`<agent-guidance-file>` whatever the repository uses (`AGENTS.md`, `CLAUDE.md`, both). Replace them;
never leave a placeholder in a committed file, and never copy another repository's name into one.
Paste-in material lives in [references/blocks.md](references/blocks.md), one section per block: this
file holds the decisions and the order, that one holds the text, and if they disagree this one is
wrong.

## The pin

Every place that builds the graph uses **one** `graphifyy` release with **no optional extras**:

- the commit hook, where the version is written down (this is the pin's only home);
- the weekly workflow, which reads the version back out of that file rather than repeating it;
- any command this runbook gives a human or an agent, as
  `uvx --from graphifyy==<version> graphify ...`.

Without the `leiden` extra, clustering falls back to networkx Louvain, and switching between them
"reshuffles every community", so one contributor who installed `graphifyy[leiden]` rewrites the whole
graph on every commit. Community numbering also depends on hash ordering, so every build needs
`PYTHONHASHSEED=0`. Pin what is current when you wire (0.9.127 at writing), not an old pin: the graph
records what built it.

**The Python version is part of the pin.** graphifyy needs Python >=3.11.5,<3.15, so the hook sets
`language_version`, and the weekly job passes the same minor version to `uvx --python`. Do not
assume the repository's own floor is safe: on the one repository measured (`requires-python =
">=3.11"`, 203 nodes), builds on 3.12 and 3.13 were byte-identical and a build on 3.11 put 10 nodes
in different communities. One measurement, so treat it as a reason to check, not a rule. Build the
graph you commit with the version the hook and the job will use, and check it (step 8).

## What the graph is reproducible across, and what it is not

**graphify's output depends on the set of files on disk, not just the tracked ones.** A graph is
byte-identical only when rebuilt from a **fresh clone with nothing generated in it**, on the same
platform, Python minor version and pin. The hazard is narrow: a generated file *inside the indexed
source tree* that git does not ignore, such as a `hatch-vcs` or `setuptools_scm` `_version.py` the
repository leaves out of its `.gitignore` (graphify skips gitignored files), and `.graphifyignore`
cannot suppress it. Settle early whether the package generates one. Without it a working checkout and a
fresh clone agree and the weekly drift pull request is rare; with it the cost ranges from one edge to
44% of community ids, and the drift pull request is most weeks. **Across operating systems it is not
reproducible either**: the same source and pin gave one edge fewer and 467 of 3,715 nodes in a
different community on Linux than on macOS. A git worktree is not a cause.
[references/reproducibility.md](references/reproducibility.md) has the measurements and a diagnostic;
read it before step 8.

**So the committed graph is built on one platform, Linux, and only there.** Two writers on different
platforms undo each other: a commit on a Mac rewrites the graph into the macOS form, and the weekly
Linux job opens a pull request that rewrites it back, every week. The commit hook therefore rebuilds
only on Linux (step 6), and the weekly job, which runs on Linux, catches up the commits made
elsewhere (step 10). The cost is that the committed graph is current to the last Linux build, not
necessarily to the last commit; [references/reproducibility.md](references/reproducibility.md) weighs
the alternatives.

Three more consequences, all of which the runbook depends on: never gate CI on a rebuild; skip the
hook in any job that runs every hook over every file (step 5); and build the graph you commit on
Linux (step 8).

---

## Runbook

### 1. Install the pinned tool and look before you wire

```bash
uv tool install --python 3.12 "graphifyy==<version>"   # or run it with uvx, as above
cd <repo>
PYTHONHASHSEED=0 graphify extract . --code-only
```

Pass `--python` with the version the hook will use. Without it `uv` picks its own default, and on one
machine that was Python 3.15, outside graphifyy's `>=3.11.5,<3.15`, so the tool ran on an interpreter
the hook and the weekly job never would. `graphify` itself does not warn.

**This graph is a survey, not the one you commit.** You are building it to find out what graphify
indexes in this repository, which is what step 2 needs. The graph that gets committed is built in
step 8, after the scope and the hook exist.

**Check**: `extract` does not write `GRAPH_REPORT.md` — only `cluster-only` and `update` do — so
read the graph itself. [references/scope.md](references/scope.md) has the node-count-per-file
one-liner and, more useful, a way to price a candidate scope from the survey without rebuilding.

Two questions. Is anything indexed that should not be — names, paths, anything the graph should not
carry? And what is in there that is not code? On one repository a third of the survey graph was YAML
mapping keys; on a monorepo, 44% was test trees. Both answers go into step 2, with numbers rather
than impressions.

### 2. Pin the scope in `.graphifyignore`

`graphify update` has **no** `--code-only` flag, and the scope `extract --code-only` used lives in
an untracked cache. So a fresh clone — which is what CI and the drift workflow are — rebuilds with a
wider scope (on one repository, ~950 extra Markdown nodes, some down a path that wants an API key),
the committed graph is not reproducible, and the weekly job fires on every run.

Write the scope into `.graphifyignore`, which is committed and which both `extract` and `update`
honour (block: *graphifyignore*). **The default is an allowlist of the library source**:

```gitignore
/*
!/src/
```

`/*` ignores every top-level entry and `!/src/` brings the source back, so a new top-level directory
stays out until someone chooses to add it. **Tests are out**,
and the pull request says so: graphify's "which tests cover this symbol" lookups need the tests in
the graph, and giving that up keeps a file small that is rewritten on every code commit. The tests
were 44% of the survey graph on one monorepo and 60% on another, and all eight repositories wired in
the second round ended up here.

**A monorepo cannot take the same form with `!/packages/*/src/` added**: that indexes nothing
("No code files found"), because git ignores a re-include under an excluded parent, and `/*` has
excluded `packages/`. Re-include `packages/`, exclude what is inside it, then re-include each `src/`:

```gitignore
/*
!/packages/
/packages/*/*
!/packages/*/src/
```

Add `!/src/` to those four lines if the repository also has a root `src/`; the two forms combine.
Measured on one monorepo with `packages/<dist>/src/` and no root `src/`, on graphifyy 0.9.119 and
0.9.127: the form with `!/packages/*/src/` added printed "No code files found" on both, and the four
lines built the graph. Check the node count after any allowlist edit.

This is a trade, not graphify's own rule: upstream advises indexing "the files you wrote" and
excluding vendored, generated and fixture files, and never says to drop tests wholesale.
[references/scope.md](references/scope.md) has what upstream says, how to price a candidate scope
from the survey, and the exceptions: a research repository whose `scripts/` hold the logic, notebooks,
a paper's `*.tex`. Depart from the default only for a stated reason, priced first.

**After editing `.graphifyignore`, delete `graphify-out/` before rebuilding.** A scope change does
not invalidate the AST cache, so `update --force` will report "No code-graph topology changes
detected" and leave the old scope's graph in place — measuring nothing.

**Check**: this is verified in step 8, once there is a committed graph to compare against.

### 3. Track the graph and nothing else

Append to `.gitignore` (block: *gitignore*):

```gitignore
graphify-out/*
!graphify-out/graph.json
```

**Check**: `git status --porcelain -uall graphify-out/` lists `graph.json` and no other path. The
`-uall` matters: without it git collapses the whole untracked directory to `?? graphify-out/` and
the check tells you nothing.

### 4. Mark it generated

Append to `.gitattributes` (block: *gitattributes*):

```gitattributes
graphify-out/graph.json merge=graphify linguist-generated=true -diff
```

`-diff` keeps it out of `git diff`, `linguist-generated=true` collapses it in pull requests, and
`merge=graphify` names the driver registered in step 7.

**Check**: after the first commit, `git diff HEAD~1` prints `Bin … bytes`, not graph contents.

### 5. Make room for it in the commit checks

The graph is one long line of compact JSON, a few megabytes, with no trailing newline. Standard
hooks will fight it, and they must be dealt with **before** the first commit:

- **a large-file check** (`check-added-large-files`, 500 KB by default) rejects it outright;
- **a JSON or general formatter** (prettier, and anything else that formats `.json`) reformats one
  line into hundreds of thousands, which destroys the whole point of the file;
- **`end-of-file-fixer`** appends the newline the tool does not write, so the hook and the tool
  rewrite the file in turn, forever;
- **a spell checker** may read it and flag typos in source identifiers — check whether this
  repository's configuration lets it see `.json` at all before excluding it.

`trailing-whitespace` and `mixed-line-ending` need no exclusion: they leave a single-line file with
no trailing space byte-identical.

Exclude `graphify-out/graph.json` from each hook that would touch it, or raise the size limit.
Block: *commit-check exclusions*. Where a hook already has an `exclude:`, merge the graph into its
pattern rather than adding a second key, which YAML resolves to whichever comes last.

Two more hooks are common in a cookiecutter repository and worth expecting:
**`check-useless-excludes`**, which fails while an `exclude:` matches no file — so your new
exclusions fail until `graph.json` is committed, which step 9 handles — and **a repository-local grep
hook**, which would report a source identifier's spelling from inside a generated file.

Then find every gate that runs **all** hooks over **all** files, and skip this hook in each. There
are at least two, and only one looks like a CI job:

- **pre-commit.ci**, configured by a `ci:` key in the file you are editing — no workflow, nothing in
  `.github/`, invisible to a search for `--all-files`. Often a *required* check, and it **autofixes
  by pushing a commit**, so unskipped it either fails every pull request or pushes a reshuffled graph
  into every branch. Treat a missing `ci:` block as a finding to confirm, not an absence: check
  whether it appears as a status check on a recent pull request.
- **a `lint` session or `Format` job** calling the runner with `--all-files`. Grep for `--all-files`
  across `noxfile.py`, `.github/workflows/` and any `Makefile`; one repository had three such gates.
  Grep for `SKIP` too — a repository that runs hooks over everything almost always skips something
  already, and that line is both the gate and the shape of the fix. Merge into any caller `SKIP`
  rather than replacing it.

The *commit-check exclusions* block has the YAML for all of this.

**Check**: run the repository's full check suite with the graph staged; nothing modifies or rejects
it. Then check the CI job that does the same thing over all files, because that one passes locally
and fails on another platform.

### 6. Rebuild the graph on every commit

Add the hook to the repository's committed commit-check configuration (block: *rebuild hook*). It
is a `local` hook pinned to `<version>`, with `pass_filenames: false`, `always_run: true`, and
`graphify update . --force` as its command (run inside the `python -c` entry, which first registers the
merge driver: step 7). The entry rebuilds only where `sys.platform` is `linux`; on macOS and Windows
it registers the driver, prints that it skipped, and passes, so a commit there leaves the graph alone.
WSL and dev containers count as Linux. This is deliberate: see the platform section above.

Check `default_stages` in that file first. Where it includes `pre-push`, this hook inherits it and
runs a second full rebuild on every push — one that can only report what the commit hook already
enforced, and that fails the push with nothing to fix in place. Pin it with `stages: [pre-commit]`,
which is probably what the repository already does for `no-commit-to-branch`.

`always_run: true` and `--force` are both load-bearing:

- **Without `always_run`, a commit that only deletes files does not rebuild the graph.** The runner
  passes only files that exist, so a deletion-only commit reports "no files to check" and skips,
  leaving the deleted code in the graph. `pass_filenames: false` does not help. The cost is one
  no-op rebuild on commits touching no code (~13s on a 5,000-node repository), and it makes any
  `exclude:` here inert.
- **Without `--force` the rebuild is incremental, and incremental drifts from full** — 5 stale nodes
  and 877 reclustered, measured. The committed graph then accumulates cruft and the weekly job,
  which does a full rebuild on a bare checkout, fires every week on a healthy repository.

Four more notes, since this is where the runbook leaves upstream's page:

- **The hook is committed, not installed per clone.** Upstream offers `graphify hook install` and a
  hand-written `.git/hooks/pre-commit`. Both are per clone, so they are missed by exactly the
  contributor who most needs them — and `graphify hook install` rebuilds *after* the commit, which
  leaves the refreshed graph uncommitted and is wrong when the graph is tracked.
- **Upstream's "skip when only the graph is staged" guard is gone**, deliberately: `always_run`
  overrides it. A second commit after staging the graph re-runs the rebuild, finds nothing to
  change and passes.
- **The entry is a `python -c` call, not `env PYTHONHASHSEED=0 …`**, because `env` is not on `PATH`
  on Windows. The same call registers the merge driver (step 7), so neither needs a per-clone step.
- **The hook does not stage the result.** Like a formatter, it rebuilds and fails; you
  `git add graphify-out/graph.json` and commit again. Say this in CONTRIBUTING (step 12) or every
  contributor meets it as a mystery.

**Check**: step 13 exercises this. Nothing to check yet — there is no committed graph.

### 7. Register the merge driver

Git refuses to take a merge-driver command from a tracked file, which is a security property, not an
oversight, so the registration cannot be committed. The **commit hook does it instead**: the entry in
step 6 runs these `git config` calls on every commit. A contributor who changed the graph has already
committed with the hook, so their own merges are covered. It does not cover a clone that merges or
rebases before its first commit, a maintainer who only pulls, or a cleaned hook cache: for those the
CONTRIBUTING section keeps the manual lines next to its merge-conflict advice.

```bash
PY="$(sed -n '1s/^#!//p' "$(command -v graphify)")"
git config merge.graphify.name "graphify graph.json union merge"
git config merge.graphify.driver "\"$PY\" -m graphify merge-driver %O %A %B"
```

Those three lines are the manual form, for a clone that has never run the hook (a contributor who
commits only with `SKIP=graphify-update`, a clone that merges or rebases before its first commit, or
a CI job that merges). They point at the interpreter rather than the `graphify` script, so merges also
work in GUI git clients, where `PATH` is not the shell's. The hook's version points at the hook
environment's interpreter and is rewritten on every commit, so a cleaned cache heals at the next
one; a merge made before that fails with a "not found" error, and the manual form fixes it.

**Check**: after one commit with the hook, `git config merge.graphify.driver` prints a path inside
the hook runner's cache, and a merge of two branches that both changed the graph (step 13) needs no
manual `git config`.

### 8. Build the graph you will commit

Now that the scope and the hook exist, build the real graph **on Linux, with the command the hook
runs**:

```bash
PYTHONHASHSEED=0 graphify update . --force
```

Run it on the hook's Python, not the installed tool's:
`PYTHONHASHSEED=0 uvx --python <language_version> --from graphifyy==<version> graphify update . --force`.

**On Linux**, because the committed graph must not be the macOS or Windows form. From a Mac, build it
in a Linux container or VM: clone the repository *inside* it rather than building on a folder shared
from the host, then copy `graph.json` out. Without one, commit the graph you built on your own
machine as a stand-in, say so in the pull request, and dispatch the drift workflow straight after the
merge (check 6): its pull request replaces the stand-in with the Linux build, and from then on only
Linux writes the file. The rest of this step is unchanged.

**From a fresh clone with nothing generated in it** — see the reproducibility section above. Your
own checkout almost certainly does not qualify: installing the package writes `_version.py`, and
that alone moves nearly half the nodes to different community ids. So:

```bash
git clone --no-hardlinks <repo> /tmp/graph-build
cd /tmp/graph-build && git checkout <branch>
PYTHONHASHSEED=0 graphify update . --force
cp graphify-out/graph.json <your working tree>/graphify-out/graph.json
```

`--no-hardlinks` because cloning a local path shares the object store by default. The path is an
example, not an instruction: the clone must live **outside the repository tree** — anything inside it
changes the graph you are building — and outside any directory the repository's own rules claim, so
check its `AGENTS.md` before using `/tmp` or a repo-relative `scratch/`. **Commit the fresh-clone
flavour**, not your checkout's: a plain checkout is what CI and the drift job reproduce, and
committing the built-tree flavour makes the drift job fire on every run.

Use `update`, not `extract` plus `cluster-only`: the two disagree, by about 90 nodes on a
5,000-node repository (because `extract` deduplicates and `update` does not) and with a fifth of
the nodes in a different community. Commit the wrong one and the first contributor's first commit
rewrites a fifth of the graph for nothing. And don't reach for `--no-label`: it leaves communities
named literally `Community 0`, so `graphify explain "AbstractQuantity"` reports
`Community: Community 213` where the `update` path reports `Community: AbstractQuantity`.

**Check, and do not skip this one**: clone fresh into another directory, check out this branch, and
run the same command. The two `graph.json` files must be byte-identical — which catches a scope still
coming from the untracked cache, an incremental rebuild, and a graph built in a dirty tree. Compare
**clone against clone**: a worktree build differs from a clone build in the single field
`built_at_commit`, which `cmp` reports as a difference and which looks like a fault but is not.

Make sure the check is not vacuous: with the graph already present and nothing changed, `update`
does not rewrite the file at all, so byte-identity is trivially true and proves nothing. Watch for
the `Rebuilt: N nodes, M edges` line (its absence means the file was never touched), or perturb the
graph first and confirm the rebuild restores its nodes and links
([references/reproducibility.md](references/reproducibility.md) has the snippet). A rebuild that does
write also sets `built_at_commit` to the current HEAD, so it differs from the committed graph in that
one field even when the graph is right.

Where the branch already carries a committed graph (a repeat of this check after step 9, or step 14),
**leave that `graph.json` in place** in the verification clone. Deleting `graphify-out/` first makes
the rebuild stamp the clone's HEAD, so the two files differ in that one field alone, with the same
size, nodes and edges, and the check reports a failure that is not one. Leaving the file in place is
also what the drift job does.

### 9. Commit the wiring and the graph

The wiring and the graph have to land in **one** commit, and there is a chicken-and-egg problem
getting there: the clone of step 8 has to see `.graphifyignore` before it can build the right graph,
but a wiring-only commit fails `check-useless-excludes`, whose patterns match nothing until
`graph.json` exists. Two phases, one commit:

```bash
# 1. the wiring, so the clone can see .graphifyignore
SKIP=graphify-update,check-useless-excludes git commit -m "chore: commit the graphify code graph" \
  .gitignore .gitattributes .graphifyignore <commit-check-config>
# 2. build in the clone (step 8), copy graph.json in, fold it into that same commit
git add graphify-out/graph.json && git commit --amend --no-edit
```

Before the first commit that carries the Markdown from steps 11 and 12, run the repository's Markdown
formatter over it: `prek run prettier --files AGENTS.md .github/CONTRIBUTING.md README.md` (the files
you edited, with `pre-commit` in place of `prek` where that is the runner). The blocks are wrapped at
100 columns, and a repository that runs prettier with `--prose-wrap=always` rewraps them at 80 and
fails the commit. Stage what the formatter changed.

Expect phase 1 to run the repository's whole hook set (the first run installs every hook
environment, which took more than two minutes and outran a two-minute tool timeout: run it in the
background), and, on a repository with a formatter you did not anticipate, to fail once: the hook
reformats a file you staged, you re-add and re-run. And expect the amend to run the repository's
**whole** hook set — type checkers included — not just the graph hook, so allow for it taking minutes the first time while
environments install. The amend runs with the graph in the index, so the exclusions now match and the
rebuild hook gets its first real test — does the hook agree with the clone-built graph? Use
`SKIP=graphify-update` on the amend only if your checkout is built, and so cannot reproduce it.
A later message-only amend after you have run the tests is the same case: do message edits first.
`uv run` (the hook runner, `pytest`) recreates the generated version file on every call, so delete it
as the **last** step before the amend, after anything that runs through `uv run`.
`--no-verify` is not the answer: it skips the rebuild hook too, which is the one you want to run.

**Check**: a fresh clone of the branch has `graphify-out/graph.json` and nothing else under
`graphify-out/`. A squash merge later does not touch the blob — the object on the branch tip and on
the default branch are the same — so there is nothing to redo after merging.

### 10. Watch for drift

Add `.github/workflows/graphify.yml` (block: *drift workflow*). Weekly and on demand, it rebuilds
with the pin read out of the commit-check config and, if the graph moved, opens or updates **one**
pull request against `<default-branch>`. It must never push to the default branch: the graph is
code-derived, but a bad rebuild is still a change nobody reviewed. It runs on Linux, the one platform
that writes the committed graph, so it is also what brings the graph up to date after commits made on
macOS or Windows, where the hook does not rebuild.

**This job depends on three things about the repository's shape, and the block as written satisfies
none of them in a protected repository.** All are invisible until its first real run, which cannot
happen until your pull request has merged. Settle them now by reading the rules
([references/drift-job.md](references/drift-job.md) has the commands):

1. **A token that may open a pull request.** `github.token` often cannot. Either the repository
   already has an App or PAT for bot pull requests, or it does none and you create one: one App per
   owner, before the first repository ([references/app-setup.md](references/app-setup.md)). Where the
   secrets are organization-level, "visible to this repository" is not "the App is installed on it":
   check both ([references/drift-job.md](references/drift-job.md)), because the first dispatch is a
   merge away.
2. **Commits that satisfy the default branch's rules.** Under `required_signatures` the action's plain
   git push is unsigned, and its pull request can only be merged with an administrator override.
   `sign-commits: true` fixes it, and also clears an unattributed-changes rule. Note any required
   status check the bot's branch cannot run, a **milestone check** being the usual one. The block has
   no milestone step: add the optional one only if that check is *required* on the default branch
   ([references/drift-job.md](references/drift-job.md)).
3. **The commit-message convention**, in the block's `commit-message` and `title`. Check what a
   `commitizen` hook actually accepts rather than assuming.

**Check**: step 13, after the merge.

### 11. Tell the agents

Add the rules block to `<agent-guidance-file>` (block: *agent rules*). It tells an agent to query
the graph before searching or reading source, how to refresh it, to repeat that rule in every
subagent prompt that explores code, when to skip the graph, and not to review the generated file.

If the repository has no such file, create `AGENTS.md`. If it has several, put the block in the one
the repository's own tooling reads and have the others point at it; do not maintain two copies.

**Check**: the block names the graph's path, the pinned refresh command, the subagent rule and the
skip conditions — all four, or an agent will do only the part it remembers.

### 12. Tell the humans

Three places, in descending length (blocks: *contributor section*, *README line*, *docs page*):

Find the file first — `ls CONTRIBUTING.md .github/CONTRIBUTING.md docs/` — because `.github/` is a
common home and GitHub treats it identically, and a repository may have **three** places contributor
docs live (a root file, a `.github/` one, and a docs page). The root and `.github/` files are
alternatives for the same text: write the section in the one that exists, or in the `.github/` one if
both do, and have the other point at it. The docs page is the exception, and gets the text itself
(last bullet below). If it lives in `.github/`, the README line's link needs the
`.github/` path (keep the link *text* as `CONTRIBUTING.md`, so the README still reads naturally), and
so does the agent-rules block's pointer. Match the file's own heading level, too: a CONTRIBUTING that
uses `#` for every section will nest the block's `###` wrongly.

- **`CONTRIBUTING.md`** gets the real explanation: what the graph is, that parsing is local
  tree-sitter work and nothing leaves the machine, that each edge is marked as read from the source
  or inferred, the merge driver (registered by the hook, with the manual form from step 7 beside the
  merge-conflict advice for a clone the hook has not run in), the rebuild-and-stage loop from step 6,
  and every escape from the blocks file. Add the line that stops the churn from reading as a bug:
  a rebuild that rewrites the graph in your checkout is expected if you have built the package —
  stage it and commit.
- **`README.md`** gets **one line** pointing at CONTRIBUTING. The README's readers are installing
  the package; a section selling someone else's tool is noise to them.
- **the documentation site** gets the CONTRIBUTING text on its contributing or development page, if
  it has one. Check first whether that page already includes `CONTRIBUTING.md` (an `{include}`
  directive or similar) — then it is there for free and there is nothing to write. If it does, any
  link you added to CONTRIBUTING must be an absolute URL, because repository-relative links break
  once the file is rendered inside the docs.

**No CONTRIBUTING at all** (a small or single-author repository): do not create one to hold a
section. Put the contributor section in the README under its own `## Code graph` heading, skip the
README line, which would point at itself, and point the agent-rules block at the README anchor.

**If the README or docs pages are executed** (Sybil, doctest, pytest-codeblocks), a Python block in
the new section would run in CI. Keep every block `bash`, and check that the collected region count
is the same before and after.

**Run every example query in the section against the committed graph before you commit it.** The
block's `<A>`/`<B>` placeholders invite a constant or a variable, which is not a node (`No node
matching ...`), and `graphify path` is directed, so a pair with a path only the other way reports "No
directed path found". Use classes and functions, and a pair `path` actually connects.

**Check**: read the README as someone who only wants to install the package. One line, pointing
elsewhere.

### 13. Verify, by breaking it

**These checks are not optional.** Wiring this profile into a repository the first time produced four
blocking defects, and every one surfaced here or in CI. None was visible by reading. Set the
verification clone up first, or checks 2 and 3 pass without testing anything: a `git clone` installs
no hooks. [references/verification.md](references/verification.md) has that setup and the traps.

Checks 1 to 3 need the hook to rebuild, so run them **on Linux**. On another platform the hook skips
and they pass without testing anything; [references/verification.md](references/verification.md) says
what to expect there instead.

1. **A rebuild in a fresh clone is byte-identical** (step 8's check). The cheapest, and it catches
   the most.
2. **A commit that deletes code.** The graph must shrink in that same commit. "No files to check"
   means `always_run: true` is missing from step 6.
3. **A merge of two branches that both changed code.** No conflict in `graph.json`. To see that the
   driver did it, repeat the merge in a clone without it: that one conflicts.
4. **A fresh clone answers a question**, taken after step 9's amend:
   `uvx --from graphifyy==<version> graphify query "how does X work"`, with no build step first.
5. **The repository-wide check job** must not rebuild the graph. It passes on your machine and fails
   in CI, so run it before the pull request, not after.
6. **The drift workflow**, which can only be dispatched **after** the merge. It should finish green,
   and open a pull request only if the committed graph was not built on Linux or code has changed
   since (the stand-in case in step 8).

Then open the pull request. Describe the five committed artefacts, not the commits.

### 14. Keep the graph current if the branch moves

If the default branch moves while you are working, the rebase leaves the committed graph stale, and
the drift job would catch it a week later. Without a Linux machine for the rebuild, leave it to the
drift job rather than committing the macOS or Windows form. Not optional even when the incoming commits look like
dependency bumps: five of them moved one graph from 697 nodes to 699, because `pyproject.toml` is
indexed.

```bash
git rebase origin/main
# rebuild on Linux in a fresh clone of the rebased branch (step 8) and copy graph.json in
git add graphify-out/graph.json && git commit --amend --no-edit
git push --force-with-lease
```

---

## Escapes

Every failure this wiring can produce has a named escape, and all of them belong in the repository
rather than only here — the *escapes* section of [references/blocks.md](references/blocks.md) lists
them for CONTRIBUTING and the agent rules. Never resolve a graph conflict by picking a side: the
file is generated, so the answer is always to rebuild it from the merged code.

## When the repository is not the assumed shape

[references/other-shapes.md](references/other-shapes.md) covers **migrating** a repository that
ignores `graphify-out/` and rebuilds it on demand, and the **variations**: another commit-check tool,
no shared commit checks at all, agent guidance under another name, no docs site, several packages in
one repository. Check it before step 5 if this is not a `prek` / `pre-commit` repository.
