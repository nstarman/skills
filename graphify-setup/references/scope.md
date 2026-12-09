# Deciding what the graph covers

Read this at step 1 of [SKILL.md](../SKILL.md), which builds a survey graph, and at step 2, which
turns the survey into `.graphifyignore`. The scope decision sets the committed file's size and
whether queries return code or noise, and it is the one judgement the runbook cannot make for you.

## What is in the survey graph

`extract` does not write `GRAPH_REPORT.md`, so read the graph. Nodes per file, worst first:

```bash
python3 -c "
import json, collections
g = json.load(open('graphify-out/graph.json'))
c = collections.Counter(n.get('source_file', '(external)') for n in g['nodes'])
for path, n in c.most_common(40): print(f'{n:6d}  {path}')
print(len(g['nodes']), 'nodes total')"
```

The key is `source_file`, not `file_path`. Edges live under `links`, not `edges` — any script you
write against the graph needs that.

## Pricing a candidate scope without rebuilding

Rebuilding to measure costs minutes on a large repository, and you must `rm -rf graphify-out`
between candidates because a scope change does not invalidate the AST cache. Simulating from the
survey is instant and accurate to within clustering: drop the nodes whose `source_file` matches the
candidate, drop the links touching them, and measure the serialised size.

```bash
python3 -c "
import json, re, sys
g = json.load(open('graphify-out/graph.json'))
for label, pat in [
    ('as surveyed',        r'$^'),
    ('yml/yaml/md/svg/png', r'\.(ya?ml|md|svg|png)$'),
    ('  + tests/',          r'\.(ya?ml|md|svg|png)$|(^|/)tests?/'),
    ('  + docs/',           r'\.(ya?ml|md|svg|png)$|(^|/)(tests?|docs)/'),
]:
    rx = re.compile(pat)
    keep = {n['id'] for n in g['nodes'] if not rx.search(n.get('source_file') or '')}
    nodes = [n for n in g['nodes'] if n['id'] in keep]
    links = [l for l in g['links'] if l['source'] in keep and l['target'] in keep]
    size = len(json.dumps({**g, 'nodes': nodes, 'links': links}, separators=(',', ':')))
    print(f'{label:24s} {len(nodes):6d} nodes {len(links):6d} links {size/1e6:6.2f} MB')"
```

A prediction within a few per cent of the built result is close enough to decide on. Measured on one
repository: 11.60 MB as surveyed, 11.29 MB with the extension globs, 5.37 MB once `tests/` went too —
and 5.31 MB with `benchmarks/`, `scripts/` and `docs/` excluded as well, which is why that repository
keeps them. Saving 0.07 MB by dropping real coverage is a bad trade, and only numbers show that.

## What graphify itself advises

Graphify's docs say a good graph "comes from the files you wrote, not from vendored packages, build
output, or secrets", skip the usual dependency, build and cache folders by default, and show a
`.graphifyignore` that excludes generated clients and a `tests/fixtures/` directory as "huge and
repetitive". They never say to drop the test suite, and they give no size budget for a committed
graph. Graphify's own "which tests cover this symbol" lookup, and its ranking of risky files by test
coverage, read the tests from the graph.

So **excluding tests is this profile's trade, not graphify's rule**, and it exists because the graph
is committed: every code commit rewrites a single-line, multi-megabyte blob. The cost to name in every
pull request is the lookups above, which then find nothing, and grep is the answer.

## Directory patterns, and the test suite

`.graphifyignore` takes gitignore syntax, not just extension globs: a bare `tests/` prunes that
directory **at any depth**, which on a monorepo catches every package's tests in one line. It also
takes `#` comments and blank lines, so the file can explain itself.

On a library of any size the extension cut is the small one and a **directory** decides the file
size. Measured on one monorepo: the extension globs removed 570 of 8,791 nodes; `tests/` removed
3,910 nodes and 11,353 edges, 44% of the survey graph and about half its bytes. On a research
repository the tests were 365 of 834 nodes, more than the library's own 341.

**The default is therefore `src/` only, and tests are out.** Eight repositories were wired in the
second round and every one ended there, after sessions had first decided it differently in different
repositories, which is the cost of leaving it as a judgement call. Depart from the default for a stated
reason and price it first: for example, a repository small enough that its tests add little to a
committed file. Say which way you went, and why, in the pull request.

## An allowlist instead of a blocklist

The default scope is an allowlist, not a growing list of exclusions:

```gitignore
/*
!/src/
```

`/*` ignores every top-level entry and `!/src/` brings the source back, so a new top-level directory
stays out until someone chooses to add it.

**A monorepo cannot take the same form with `!/packages/*/src/` added**: that indexes nothing ("No
code files found"), because git ignores a re-include under an excluded parent, and `/*` has excluded
`packages/`. Re-include `packages/`, exclude what is inside it, then re-include each `src/`:

```gitignore
/*
!/packages/
/packages/*/*
!/packages/*/src/
```

Add `!/src/` to those four lines if the repository also has a root `src/`; the two forms combine.
Measured on one monorepo with `packages/<dist>/src/` and no root `src/`, on graphifyy 0.9.119 and
0.9.127: the form with `!/packages/*/src/` added printed "No code files found" on both, and the four
lines built the graph. Check the node count after any allowlist edit. The *graphifyignore* block has
the same form.

Comments and blank lines are allowed; use them to say what is left out and why, and give the reason, not node counts, which go stale at the next commit.

Price it from the survey first, as above. Two things the simulation gets wrong:

- It drops every node with no `source_file`, which are the external imports (58 of 399 nodes in one
  repository), so the built graph is a little larger than the prediction (341 predicted, 399
  built).
- It cannot see what a rebuild will index that the survey did not, such as shell scripts (graphify
  classifies a file by its shebang as well as its extension).

### A research repository

A repository that holds experiments as well as a package (`src/`, `tests/`, `specs/`, `scripts/`,
`slurm/`, `results/`, `examples/`, `docs/`) is dominated by things that are not the library, and
the survey is where that shows. One such repository had 1,353 survey nodes of which `src/` was 341:

- **Data and job scripts contributed nothing.** `results/` and `slurm/` gave zero nodes at any scope,
  because graphify has no extractor for `.npz` or `.sbatch`, so the feared case of data swamping the
  graph does not occur.
- **Prose about the code is what swamps it.** Markdown and YAML are indexed as headings and mapping
  keys: 172 nodes from `specs/`, 103 from agent skills under `.claude/`, 146 from a spec-kit's
  `.specify/` templates and scripts. A list of extensions does not name that, but a directory
  allowlist does.
- **Drivers that call into the library are glue.** Two argparse scripts of 220 lines were 12 nodes
  and put no logic in the graph that `src/` does not already have.
- **`.claude/worktrees/` holds whole copies of the repository** where sessions use worktrees, so a
  rebuild in a checkout that has them would index the repository again for each one. An allowlist
  makes that impossible without a special case.

## Repository-specific exclusions worth checking for

- `*.ipynb` — notebooks extract a node per cell and swamp a repository that keeps examples.
- `*.tex`, `*.bib`, `*.pdf` — a paper repository's manuscript, which is not code.
- generated API stubs, vendored trees, data directories, job scripts.
- `graphify-out/` itself needs **no** entry: its own files do not perturb the walk, which is what
  makes the profile coherent at all.
