# What the graph is reproducible across, and what it is not

Read this once, before step 8 of [SKILL.md](../SKILL.md). It is the background behind three of the
runbook's instructions: why the committed graph is built in a fresh clone, why no CI job may gate on
a rebuild, and why the weekly drift job opens pull requests on a healthy repository.

**graphify's output depends on the set of files on disk, not just the tracked ones.** This is the
single most important property of the tool for this profile, and the least obvious. Pin,
`PYTHONHASHSEED=0`, `.graphifyignore` and `--force` buy you a graph that is byte-identical from a
**fresh clone with nothing generated in it** — and nothing beyond that:

| built the same way | result |
|---|---|
| same OS, fresh clone, nothing generated in it | byte-identical across independent clones, warm cache or cold |
| a checkout holding a generated `src/**/_version.py` that git does not ignore | identical nodes and community *names*; up to 44% of community *ids* move, or none do, plus an edge or two |
| different OS | a few edges differ, nothing else: 3 of 9,674 measured |
| different Python minor version | measured once: 3.12 and 3.13 identical, 3.11 put 10 of 203 nodes in different communities |

Three faults, worth keeping apart:

- **The hazard is a generated file *inside the indexed source tree* that git does not ignore** — not
  a built checkout in general. graphify skips files that `.gitignore` covers: on graphifyy 0.9.119 and
  0.9.127, eleven gitignored `_version.py` files in a monorepo left a cold rebuild byte-identical, an
  ignored `.py` file was skipped, and the same file left unignored was indexed (and, with `_version.py`,
  moved four community ids). Earlier measurements here of a `_version.py` moving the graph did not
  record whether git ignored it, and they could not be reproduced with an ignored one.
  A `.venv/`, a results file and a JAX cache added to one repository changed the graph not
  at all; a generated `src/<pkg>/_version.py` is what moves it. So the question to answer per
  repository is narrow: **does this package generate a version file?** `hatch-vcs` or
  `setuptools_scm` means yes, unless the repository gitignores the file; a static `version = "..."` in `pyproject.toml` means no, and then a
  working checkout and a fresh clone agree and the weekly drift pull request is rare rather than
  near-weekly. That difference is big enough to change whether the profile is worth wiring.
  Measured on a 700-node repository, adding a 24-line `_version.py` — which that repository
  extracted no nodes from, though another extracted one —
  moved 310 of 699 nodes (44%) to a different community id and reclassified one edge. But the
  magnitude does not generalise: on a 591-node repository the same file moved **no** communities and
  changed exactly one edge, and on a paper repository, one edge and nothing else. Read the mechanism
  as the rule and the number as unknown — a one-edge diff is not a sign your repository is exempt,
  and 44% is not what to expect. **`.graphifyignore`
  cannot suppress this**: the scope file filters symbol extraction, not the directory walk, so an
  ignored-but-present file still perturbs ordering. This is the first thing anyone reaches for and
  it does not work.
- **A git worktree is not a cause at all.** `.git` is a file there rather than a directory, so the
  scan sees one more entry, and that changes nothing: the cleanest measurement found a worktree
  build and a clone build differing in exactly one field, `built_at_commit` — zero nodes, edges or
  communities. Worktrees got the blame earlier because a worktree is where an agent happens to have
  run a build. One consequence for step 8: `cmp` between a worktree build and a clone build fails on
  that single field and looks like a scope or cache fault, so compare **clone against clone**.
- **Across operating systems, clustering is stable and edge extraction is not.** Identical node ids,
  community ids and community names, and three `imports_from` edges present on macOS and absent on
  Linux — nothing added, nothing reclassified. The committed graph carries the flavour of whichever
  platform last built it; the difference runs both ways.

The diagnostic, when a rebuild does not match and you need to know why, lists the source files git
neither tracks nor ignores, which are the ones graphify indexes without anyone having committed them:

```bash
git ls-files --others --exclude-standard -- '*.py' '*.pyi' | grep -Ev '^(\.venv|\.nox)/'
```

Do not look at the ignored files (`git status --ignored`, the `!!` lines) for this: graphify skips
those, so a gitignored `_version.py` is not the reason your rebuild differs from CI's. What is left
here — typically `src/**/_version.py` where the repository does not gitignore it, one per
distribution on a monorepo, plus generated `.pyi` stubs — is. Where the list is empty and the rebuild
still differs, the cause is something else: step 8's other checks (scope, cache, incremental build).
One trap: `git status --porcelain -- 'packages/*/src'` prints nothing for files under `src/`, because a
wildcard pathspec does not match the files beneath the directory it names (seen on git 2.54), so use the
`ls-files` form or a plain `grep` over the whole status.

**What this costs, said plainly.** Every package that generates a version file git does not ignore —
anything on hatch-vcs or setuptools_scm that leaves it out of `.gitignore` — has this the moment
someone installs it. So a
contributor with a working environment rebuilds a different graph, their hook rewrites it, and they
commit that; the weekly job then normalises it back. In such a repository the drift pull request is
**not occasional, it is most weeks**. It is one line, generated, collapsed by GitHub and union-merged,
so it costs a click — but decide knowingly, and tell the repository so in CONTRIBUTING.


## The three consequences

The runbook depends on all three:

- **Never gate CI on a rebuild.** A job that rebuilds and compares fails permanently for everyone
  not on the platform that built the committed graph.
- **A repository-wide "run every hook over every file" job must skip this hook** (step 5). That is
  the shape of gate that will bite: it passes on your machine and fails in CI.
- **The weekly job will occasionally normalise the graph to its own platform** (step 10). It is a
  real pull request that changes three edges and nothing else. Expected, not a bug — but say so in
  the pull request, or a reviewer will read it as one.

## Building on top of a graph is not building from scratch

`update --force` clusters starting from the graph already on disk. Same changed tree, two builds,
measured on a 400-node graph: one on top of the committed graph, one after `rm -rf graphify-out`.
Identical nodes and links, **207 of 400 community ids different**. So once a repository has a
committed graph its community numbering depends on the history of rebuilds, not only on the tree:

- the **first** graph is the from-scratch one (step 8), and that is the canonical flavour;
- every later hook rebuild is on top of the previous graph, and so is the weekly job's, so they agree
  with each other and leave an unchanged graph untouched;
- a from-scratch rebuild of a later commit (step 14's "rebuild in a fresh clone") gives an equivalent
  graph with different community ids. That is not drift and not a fault.

After a **scope change** the committed graph is the old scope's, and building on top of it gave a
different numbering from scratch for every node. So `rm -rf graphify-out` in the clone before the
build, even though a fresh clone looks clean: it carries the committed graph.

## Making the byte-identity check mean something

With `graph.json` already present and nothing changed, `update --force` does not rewrite the file at
all: no `Rebuilt: N nodes, M edges` line, just "Code graph updated". Byte-identity is then trivially
true, so step 8's check can be ticked without having tested anything. Either watch for that
`Rebuilt:` line, or perturb the graph first and confirm the rebuild restores it. Run this in a clone of
the pushed branch, where `HEAD` holds the committed graph:

```bash
python3 -c "
import json; p='graphify-out/graph.json'
g=json.load(open(p)); g['nodes']=g['nodes'][:-50]
json.dump(g, open(p,'w'), separators=(',',':'))"
rm -rf graphify-out/cache graphify-out/manifest.json
PYTHONHASHSEED=0 graphify update . --force      # must print 'Rebuilt:'
python3 - <<'PY'
import json, subprocess
a = json.loads(subprocess.check_output(['git', 'show', 'HEAD:graphify-out/graph.json']))
b = json.load(open('graphify-out/graph.json'))
same = a['nodes'] == b['nodes'] and a['links'] == b['links']
other = [k for k in a if k not in ('nodes', 'links') and a[k] != b.get(k)]
print('PASS' if same else 'FAIL', '- other fields that differ:', other)
PY
```

Leave the committed `graph.json` in place in that clone. Where `graph.json` is absent, the rebuild also
stamps the clone's HEAD into `built_at_commit`, so two such builds from different commits differ in
that field alone, which is a false failure of the byte-identity check.

**Expect `PASS - other fields that differ: ['built_at_commit']`.** Compare nodes and links, not bytes:
a rebuild that actually writes sets `built_at_commit` to the current HEAD, and a committed graph was
built at an earlier commit, because it cannot contain its own hash. A `git diff --quiet` here fails on
that one field even when the graph is correct. This was checked on a 431-node graph rebuilt on Python
3.15 from a 50-node perturbation: nodes and links identical, `built_at_commit` the only difference.
