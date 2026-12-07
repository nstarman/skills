# Paste-in blocks

One section per block, in the order [SKILL.md](../SKILL.md) calls for them. Copy-paste material
only: the reasoning is in SKILL.md, and if the two disagree, SKILL.md is wrong.

The Markdown blocks are wrapped at 100 columns. A repository running `prettier --prose-wrap=always`
rewraps them at 80 and fails the first commit that carries them, so run its formatter over the new
Markdown first: `prek run prettier --files AGENTS.md .github/CONTRIBUTING.md README.md` (the files you
edited), then stage the result.

Replace `<version>`, `<default-branch>` and `<agent-guidance-file>` everywhere. Nothing here may
carry another repository's name into the one being wired.

## gitignore

```gitignore
# graphify: track the graph itself; everything else here is rebuilt locally
graphify-out/*
!graphify-out/graph.json
```

## graphifyignore

`.graphifyignore`, committed, read by both `extract` and `update`. Without it a fresh clone indexes
more than your working copy did, because the scope `extract --code-only` used lives in an untracked
cache.

The default is an allowlist of the library source. It worked first time on a small repository (203
nodes, all from `src/`):

```gitignore
# Index only the package source; everything outside src/ is out.
/*
!/src/
```

A monorepo cannot just add `!/packages/*/src/`: that indexes nothing ("No code files found"), because
git ignores a re-include under an excluded parent. For `packages/<dist>/src/` the form is four lines
(add `!/src/` if there is a root `src/` too):

```gitignore
/*
!/packages/
/packages/*/*
!/packages/*/src/
```

Say in CONTRIBUTING and the agent rules that tests are not indexed, so the graph cannot say which
tests cover a symbol and grep is the answer ([scope.md](scope.md) has the reasoning, and what
graphify itself advises).

The blocklist form is the exception, for a repository with a stated reason to index more than `src/`.
Lead with the extension globs, because for a Python library YAML is usually the biggest single noise
source and it is pure mapping keys, not structure (on one repository 258 nodes from `.github/workflows`,
58 from `mkdocs.yml`, 20 from the commit-check config), and the globs beat a `.github/` entry, which
misses the root-level files:

```gitignore
*.yml
*.yaml
*.md
*.svg
*.png
```

Add `*.tex`, `*.bib`, `*.pdf` only where there is prose or a paper.

A bare `dir/` entry prunes that directory at **any** depth, gitignore-style — on a monorepo that one
line, not the extension list, decides the file's size. `#` comments and blank lines are allowed, so
the file can explain its own choices. `graphify-out/` needs no entry: its own files do not perturb
the walk. [scope.md](scope.md) has the rest, including how to price a candidate scope.

Delete `graphify-out/` after editing this file and before rebuilding: a scope change does not
invalidate the AST cache, so a rebuild would otherwise leave the old scope's graph in place.

## gitattributes

```gitattributes
graphify-out/graph.json merge=graphify linguist-generated=true -diff
```

## commit-check exclusions

For `prek` / `pre-commit`, add the exclusion to each hook that would touch the graph. The names
below are the common ones; check the repository's own config for others that match `.json`.

```yaml
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: <existing rev>
    hooks:
      - id: check-added-large-files
        exclude: ^graphify-out/graph\.json$
      - id: end-of-file-fixer
        exclude: ^graphify-out/graph\.json$

  - repo: https://github.com/rbubley/mirrors-prettier
    rev: <existing rev>
    hooks:
      - id: prettier
        exclude: ^graphify-out/graph\.json$

  - repo: https://github.com/codespell-project/codespell
    rev: <existing rev>
    hooks:
      - id: codespell
        exclude: ^graphify-out/graph\.json$
```

If a hook already has an `exclude:`, merge the graph into its pattern (`^(notebooks|AUTHORS\.rst|graphify-out/graph\.json)$`) rather than adding a second `exclude:` key: YAML keeps whichever key comes last and silently drops the other.

Check the spell checker before adding that last exclusion: whether it reads the graph depends on how
the repository configures it, and if it already skips JSON there is nothing to exclude.

`trailing-whitespace` and `mixed-line-ending` need no exclusion: a single line with no trailing
space comes back byte-identical.

If the file has a `ci:` block, pre-commit.ci runs every hook over every file on its own runners —
often as a required check, and it autofixes by pushing a commit. Skip this hook there:

```yaml
ci:
  skip: [graphify-update]
```

`check-added-large-files` can take `args: ["--maxkb=8192"]` instead, if the repository would rather
keep the check on the graph than exclude it. The formatter exclusions are not optional: a formatter
that reformats the graph, or appends the newline the tool does not write, makes the file churn or
fight the hook on every commit.

## rebuild hook

```yaml
  # Keeps the committed code graph (graphify-out/graph.json) in step with the code.
  # Like a formatter: if the graph changed, stage it and commit again.
  # Skip once with `SKIP=graphify-update git commit ...`.
  - repo: local
    hooks:
      - id: graphify-update
        name: graphify update
        language: python
        # graphifyy requires >=3.11.5,<3.15, and `language: python` otherwise builds the hook's
        # environment with whatever Python the hook runner itself is on. On a runner using 3.15 the
        # install fails with a pip error naming no version at all, and the contributor gets no graph
        # and no clue. Pin a version inside that range, and use the same one in `uvx --python` in
        # the drift workflow: the graph's communities differ between Python 3.11 and 3.12+, so the
        # repository's own 3.11 floor can be the wrong choice. Build the committed graph with it.
        language_version: python3.12
        additional_dependencies: ["graphifyy==<version>"]
        # Three jobs in one Python call, so there is no `env` to be missing on Windows and no
        # per-clone setup to forget: register the merge driver, rebuild only on Linux, rebuild.
        # graphify does not build the same graph on every operating system (on one repository a
        # Linux build had one edge fewer and 467 of 3,715 nodes in other communities than a macOS
        # one), so the committed graph is Linux's, and a commit on macOS or Windows leaves it alone
        # for the weekly Linux job to refresh. `sys.platform == 'linux'` is true on WSL too. The skip
        # message shows only with `prek run -v`; `sys.exit(print(...))` exits 0. The driver points at
        # this hook environment's own interpreter, and is rewritten on every commit, so a cache
        # that was cleaned heals itself at the next one. A failed `git config` stops the commit
        # (check_call) rather than leaving the driver silently missing. No `: ` inside the string (a YAML plain
        # scalar, so the skip message has none either), hence `dict(...)` rather than a `{...}` literal. `chr(39)` and `chr(92)` are a single
        # quote and a backslash: the path is quoted for the shell git runs the driver in, with forward
        # slashes on Windows, and the entry itself is double-quoted so cannot hold either.
        entry: python -c "import os, subprocess, sys; subprocess.check_call(['git', 'config', '--local', 'merge.graphify.name', 'graphify graph.json union merge']); subprocess.check_call(['git', 'config', '--local', 'merge.graphify.driver', chr(39) + sys.executable.replace(chr(92), '/') + chr(39) + ' -m graphify merge-driver %O %A %B']); sys.platform == 'linux' or sys.exit(print('skipped on this platform; the committed graph is built on Linux only')); sys.exit(subprocess.call(['graphify', 'update', '.', '--force'], env=dict(os.environ, PYTHONHASHSEED='0')))"
        pass_filenames: false
        always_run: true
        # Only where `default_stages` includes `pre-push`: without this the hook runs a second full
        # rebuild on every push, which can only repeat what the commit hook already enforced.
        stages: [pre-commit]
```

If the file has a `ci:` block, pre-commit.ci runs every hook over every file on its own runners —
often as a required check, and it autofixes by pushing a commit. Skip this hook there:

```yaml
ci:
  skip: [graphify-update]
```

Exclude this hook from any job that runs every hook over every file — `SKIP=graphify-update`, or
that job's own skip list. On Linux such a job rebuilds the graph, and fails whenever the committed
copy is behind the code, which is routine now that commits on other platforms do not rebuild it.

Check the pin's `Requires-Python` against the repository's floor before wiring: a repository whose
minimum Python is above graphifyy's ceiling has no valid `language_version`, and that is worth
knowing in advance rather than at a contributor's first commit. Then confirm the version you chose
builds the same graph as its neighbours: in a fresh clone per Python (say 3.11, 3.12 and 3.13) run
`PYTHONHASHSEED=0 uvx --python <minor> --from graphifyy==<version> graphify update . --force`, then
`git diff --quiet -- graphify-out/graph.json`.

`always_run: true` is what makes the hook fire on a commit that only deletes files — without it the
runner finds no existing files to check, skips the hook, and the deleted code stays in the graph.
It also means any `exclude:` here would be ignored, so there is none.

`--force` makes the rebuild full rather than incremental, so the hook's output matches what a fresh
clone produces and the drift workflow below stops firing on a healthy repository.

`additional_dependencies` pins the release in an isolated environment, and this line is the pin's
only home: the workflow below reads the version back out of this file. `prettier` folds the long
`entry` onto several lines; that is the same string.

The entry uses Python rather than `env PYTHONHASHSEED=0 …` because `env` is not on `PATH` on
Windows, and a pre-commit hook has no environment-variable field.

A repository that would rather have every platform rebuild (and accept the weekly pull request that
follows each non-Linux commit) deletes the `sys.platform == 'linux' or …` clause; read
[reproducibility.md](reproducibility.md#which-platform-writes-the-graph) first.

## drift workflow

`.github/workflows/graphify.yml`. Three things to settle before using it:

- **Pin the actions** the way this repository's other workflows pin theirs — copy the `uses:` lines
  from a sibling workflow rather than taking the tags below.
- **Decide how the pull request gets opened.** `github.token` often cannot open one, either because
  it is read-only or because Actions is not permitted to. Where it can, drop the app-token step and
  pass `token: ${{ github.token }}`. Where it cannot, mint a token the way this repository already
  does for bot pull requests — the app-token step below, or a PAT.
- **Keep `sign-commits: true` if the default branch requires signed commits**, which is what makes
  the pull request mergeable without an administrator override. It is harmless otherwise. Confirm the
  input exists at the SHA you pin to, not just in the major version.
- **The `grep` must not be loosened**: `[0-9.]*` matches the empty string, so a comment that merely
  mentions `graphifyy==` would be picked up as a second pin and break the `uvx` call.

```yaml
name: Refresh code graph

# Rebuilds graphify-out/graph.json and opens a pull request if it drifted from the code, e.g.
# because someone committed with SKIP=graphify-update. Never pushes to the default branch: the
# graph is code-derived, but a bad rebuild is still a change nobody reviewed.
#
# This runs on Linux, and the committed graph is the Linux build: graphify does not build the same
# graph on every operating system, and two writers on different platforms would rewrite each
# other's graph every week. The commit hook rebuilds only on Linux, so a commit made on macOS or
# Windows can leave the graph behind the code; the pull request this job opens brings it up to
# date. That is the job working, and a graph that already matches opens nothing.

on:
  workflow_dispatch:
  schedule:
    - cron: "0 7 * * 1" # Mondays, 07:00 UTC

concurrency:
  group: ${{ github.workflow }}
  cancel-in-progress: false

jobs:
  refresh:
    name: Rebuild graph
    runs-on: ubuntu-latest
    permissions:
      contents: read

    steps:
      # Only needed where github.token cannot open a pull request. The app needs
      # "Contents: Read and write" and "Pull requests: Read and write".
      - name: Mint a GitHub App token
        id: app-token
        uses: actions/create-github-app-token@v3
        with:
          app-id: ${{ secrets.<APP_ID_SECRET> }}
          private-key: ${{ secrets.<APP_PRIVATE_KEY_SECRET> }}

      - uses: actions/checkout@v5
        with:
          persist-credentials: false

      - uses: astral-sh/setup-uv@v6

      # The version is pinned once, in the commit-check config, so this job clusters the graph
      # exactly the way the commit hook does.
      - name: Rebuild graph
        run: |
          # Require at least one digit and take the first hit, so a mention of the package in a
          # comment cannot be picked up as a second "pin".
          pin=$(grep -oE 'graphifyy==[0-9]+(\.[0-9]+)*' .pre-commit-config.yaml | head -1)
          if [ -z "$pin" ]; then
            echo "::error::no graphifyy== pin found in .pre-commit-config.yaml"
            exit 1
          fi
          echo "Rebuilding with $pin"
          # Same minor version as the hook's language_version (graph communities were seen to
          # differ on 3.11).
          PYTHONHASHSEED=0 uvx --python 3.12 --from "$pin" graphify update . --force

      # A rebuild on one platform is byte-for-byte reproducible — .graphifyignore pins what is
      # indexed, PYTHONHASHSEED=0 pins community numbering, and update leaves graph.json untouched
      # when nothing changed — so a plain diff is a true drift check. It is only a true check
      # because the committed graph is also built on Linux; one built elsewhere differs from this
      # rebuild even when the code has not moved, and opens one pull request to replace it.
      - name: Check for drift
        id: drift
        run: |
          if git diff --quiet -- graphify-out/graph.json; then
            echo "drifted=false" >> "$GITHUB_OUTPUT"
            echo "The committed graph matches a fresh rebuild."
          else
            echo "drifted=true" >> "$GITHUB_OUTPUT"
            echo "The committed graph has drifted from the code."
          fi

      - name: Open pull request
        if: steps.drift.outputs.drifted == 'true'
        uses: peter-evans/create-pull-request@v8
        with:
          token: ${{ steps.app-token.outputs.token }}
          # Under a required-signatures ruleset the action would otherwise push with plain git, the
          # commit would be unsigned, and the pull request could only be merged with an
          # administrator override. This commits through the GitHub API so GitHub signs it, and
          # attributes it to the app, which also clears an unattributed-changes rule.
          sign-commits: true
          add-paths: graphify-out/graph.json
          # Match the repository's commit-message convention, checking what it actually accepts:
          # one repository on cz-conventional-gitmoji rejected a plain "chore(graph):" subject and
          # another accepted it. The title becomes the squash subject.
          commit-message: "chore(graph): refresh the committed code graph"
          title: "chore(graph): refresh the committed code graph"
          body: |
            Rebuild of `graphify-out/graph.json` on Linux. Either code changed in a commit made where
            the commit hook does not rebuild (macOS or Windows), or the committed graph was built
            on another operating system, and graphify does not build the same graph on every one.

            Generated output, one line, collapsed by GitHub. Nothing to review beyond a green build.
          branch: chore/refresh-graphify
          delete-branch: true
```

### Optional: a milestone

Add this only where the default branch **requires** a milestone: a "Milestone Check" status that is a
*required* check in the ruleset or branch protection, not merely a workflow that exists. Where it is
not required, leave it out; the bot's pull request merges without one.

Check what milestone the repository gives its own pull requests (Dependabot's are the model) before
trusting the pick below. "The highest-numbered open milestone" is a guess: in one repository it would choose
`v0.1.x`, a milestone with nothing in it. Replace
the `sort -n | tail -1` with the repository's real rule (a fixed title, the milestone with the
earliest due date, the one Dependabot uses) if that differs.

Where the repository keeps `.x` maintenance milestones for release branches, the highest-numbered pick chooses one of those (coordinax: `v0.24.x`, not the next release `v0.25.0`).
Replace the pipeline with the lowest open milestone named like an exact version, which is the next
release:

```bash
number=$(gh api --paginate "repos/$GITHUB_REPOSITORY/milestones?state=open" \
  --jq '.[] | select(.title | test("^v[0-9]+\\.[0-9]+\\.[0-9]+$")) | "\(.title) \(.number)"' \
  | sort -V | head -1 | cut -d' ' -f2)
```

Run it against the real repository before committing it, and adjust the title pattern to the
repository's naming.

Put `issues: read` in the job's `permissions`, add this step before *Open pull request*, and add
`milestone: ${{ steps.milestone.outputs.number }}` to that step's `with:`:

```yaml
      # Picks the highest-numbered open milestone (all pages); confirm that is the repository's rule.
      # With none open the pull request has no milestone, and the required check blocks it.
      - name: Pick a milestone
        id: milestone
        if: steps.drift.outputs.drifted == 'true'
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          number=$(gh api --paginate "repos/$GITHUB_REPOSITORY/milestones?state=open" \
            --jq '.[].number' | sort -n | tail -1)
          echo "number=$number" >> "$GITHUB_OUTPUT"
```

`peter-evans/create-pull-request` is doing real work here: it opens a pull request or updates the
existing one, with no hand-rolled "is there already one open" check to get wrong.

Reading the job's log: `No code-graph topology changes detected; outputs left untouched` means **no
drift** — the rebuild ran and left `graph.json` byte-identical, which is what makes `git diff
--quiet` a true check. On a repository with nothing to do the log may show neither that line nor a
`Rebuilt:` line, so read the drift step's own output rather than hunting for a phrase.

## agent rules

Into `<agent-guidance-file>`, as its own section.

```markdown
## Code graph

This repository has a committed graphify knowledge graph at `graphify-out/graph.json`: every
symbol, the links between them, the architectural hubs, and which subsystem each symbol belongs
to. It is built from the source by tree-sitter, so it is as current as the last commit.

Querying it is cheaper and more accurate than grepping. The rules:

- For any question about this codebase, query the graph **before** your first grep, glob or
  source-file read:
  - `graphify query "<question>"` — a scoped subgraph for a plain-language question
  - `graphify explain "<symbol>"` — one symbol and its neighbours
  - `graphify path "<A>" "<B>"` — how two things connect
  - `graphify-out/GRAPH_REPORT.md` — hubs and subsystems, for broad architecture review only

  Read source files for the lines a query has already located, not to find them.

- Put this rule in every subagent prompt you write that explores the code. A subagent that greps
  from scratch undoes the point of the graph.
- After changing code, refresh it: `PYTHONHASHSEED=0 graphify update . --force` — tree-sitter
  only, no model call, no network. `--force` keeps your rebuild equal to the one the commit hook
  and CI produce; without it the rebuild is incremental and drifts.
- The committed graph is built on **Linux**. On Linux, the commit hook refreshes it and you commit the
  result. On macOS or Windows the hook does not rebuild, and a rebuild you run is for querying only:
  graphify builds a slightly different graph there, so committing it would be rewritten by the
  weekly Linux job. Run `git restore graphify-out/graph.json` before you stage, and do not stage it.
  The committed graph then lags code that changed since the last Linux build; the weekly job brings
  it up to date.
- Ignore `built_at_commit` in the graph, and `GRAPH_REPORT.md`'s "built from commit … compare to
  check if the graph is stale". `update` leaves that field alone when nothing changed and sets it to the
  current HEAD whenever it rebuilds, so it names whichever commit last rebuilt the graph and is not a
  staleness signal. Do not rebuild on the strength of it.
- Use the pinned release, the one in the commit-check config, so your rebuild clusters the same way
  the hook does: `uvx --from graphifyy==<version> graphify ...`.
- `graphify-out/graph.json` is generated. Do not read it directly, do not review it in a diff, and
  do not hand-resolve a conflict in it: rebuild it instead.
- On Linux, a rebuild that rewrites the graph in this checkout is **expected** if the package has
  been installed or the tests have been run here, where git does not ignore a generated
  `_version.py`: graphify's output depends on which files are on disk. Stage it and commit; it is not
  a bug and not a reason to skip the hook.
- Skip the graph only when the task is about the graph tooling itself being stale or wrong, or when
  asked to. An uncommitted or just-rebuilt graph file is normal and is not a reason to skip it.
```

## contributor section

Into `CONTRIBUTING.md`, near the development-setup steps.

````markdown
### The code graph

`graphify-out/graph.json` is a [graphify](https://github.com/Graphify-Labs/graphify) map of this
repository: its symbols and the relationships between them. AI assistants query it instead of
grepping, and you can too. Extraction is local tree-sitter parsing — no model call, and nothing
leaves your machine — and every edge is marked `EXTRACTED` (explicit in the source) or `INFERRED`
(resolved by graphify), so you can tell what was read from what was deduced.

The graph is committed, and the commit checks rebuild it **on Linux**; the same hook registers the
merge driver that lets two branches which both changed the graph merge cleanly. On macOS and Windows
the hook leaves the graph alone, because graphify builds a slightly different graph on each
operating system and the weekly job, which runs on Linux, would rewrite it back. So the committed
graph is current to the last Linux build, and the weekly job catches up what was committed elsewhere. The first hook run in a clone
(a commit, or the runner's `run graphify-update`) registers it, so there is nothing to set up
beforehand. To query it, install the pinned release:

```bash
uv tool install "graphifyy==<version>"
```

Then query it:

```bash
graphify query "how are <things> converted"   # a scoped subgraph for a question
graphify explain "<SomeClass>"                # one symbol and its neighbours
graphify path "<A>" "<B>"                     # how two things connect
```

`path` follows edge direction, so a pair that connects one way reports "No directed path found" the
other. Put `--undirected` **after** the two names to ignore direction; before them it is read as a
node name.

Day to day:

- On Linux the rebuild runs with your other commit checks. Like a formatter, it rebuilds and stops
  the commit; `git add graphify-out/graph.json` and commit again. On macOS and Windows it does
  nothing. If you rebuild there to query current code, run `git restore graphify-out/graph.json`
  before you commit, so your platform's form of the graph does not land.
- Commit without rebuilding: `SKIP=graphify-update git commit ...`. A clone that only ever commits
  that way never registers the merge driver; register it by hand:

  ```bash
  PY="$(sed -n '1s/^#!//p' "$(command -v graphify)")"
  git config merge.graphify.name "graphify graph.json union merge"
  git config merge.graphify.driver "\"$PY\" -m graphify merge-driver %O %A %B"
  ```

- A conflict in `graph.json` from a merge or rebase before this clone's first commit means the merge
  driver was not registered yet (the hook does it): run the three `git config` lines above, then
  redo the merge.
- If a rebuild is ever refused because the graph would shrink — you deleted code — use
  `GRAPHIFY_FORCE=1 git commit ...`. It usually just shrinks and says nothing.
- If the graph ever conflicts in a merge, rebuild rather than edit it:
  `rm graphify-out/graph.json && PYTHONHASHSEED=0 graphify update . --force &&
  git add graphify-out/graph.json` (POSIX shell).
- A changed `graph.json` in a pull request is generated output. It is one line, collapsed by
  GitHub, and is not reviewed.
- On Linux, the rebuild may rewrite the graph the first time you commit in a working environment.
  That is expected where git does not ignore a generated `_version.py`: graphify's output depends
  on which files are on disk, so a built checkout and a fresh clone disagree about community
  numbering even though the symbols are identical.
````

## README line

Into the contributing or development pointer near the end of `README.md`. One line.

```markdown
Contributors and AI assistants: this repository ships a queryable code graph — see
[CONTRIBUTING.md](CONTRIBUTING.md#the-code-graph).
```

If CONTRIBUTING lives in `.github/`, fix the path but keep the link text:
`[CONTRIBUTING.md](.github/CONTRIBUTING.md#the-code-graph)`.

## docs page

Check first whether the site's contributing page already includes `CONTRIBUTING.md` — an
`{include}` directive or the equivalent. If it does, there is nothing to write: the section is
already on the site, and the only thing to watch is that any link you added to `CONTRIBUTING.md`
is an absolute URL, since repository-relative links break when the file is rendered inside the
docs.

Otherwise: the same text as the *contributor section* block above, adjusted for the site's markup,
with the heading at the page's own level. If the site has no such page, skip it rather than making
one for this.

## escapes

These belong in the wired repository, in the *contributor section* and the *agent rules* above.
This skill is read once, by whoever wires the repository; the repository is read by everyone after.

| Situation | Escape |
|---|---|
| Commit without rebuilding | `SKIP=graphify-update git commit ...` — the hook runner's own mechanism |
| A rebuild refuses because the graph would shrink (rare; it generally just shrinks) | `GRAPHIFY_FORCE=1 git commit ...` |
| The graph conflicts on merge anyway | Rebuild rather than hand-edit: `rm graphify-out/graph.json && graphify update . --force && git add graphify-out/graph.json` |
| An automated commit runs where graphify is not installed | Install it in that job, or set `SKIP=graphify-update` for those commits |
| The graph has fallen behind the code | On Linux: `PYTHONHASHSEED=0 uvx --from graphifyy==<version> graphify update . --force`, then commit it. Elsewhere, run the *Refresh code graph* workflow and merge its pull request |

Never resolve a graph conflict by picking a side: the file is generated, so the answer is always to
rebuild it from the merged code. A union merge also leaves the graph slightly fat — a few more
nodes than a clean rebuild gives — which the next commit's rebuild cleans up on its own.

