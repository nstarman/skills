# skills

Agent skills I publish — instructions, references and scripts that an AI coding
agent loads when a task calls for them. This repository is their registry: skills
kept here are folders with a `SKILL.md` at the top, and skills that live with the
code they describe (quax, unxt, figpress-apps) are registered in `registry/` and listed
alongside them, linked to their home repository.

<!-- skills:table:start -->
| Skill | For | From |
| --- | --- | --- |
| [`diataxis`](diataxis/) | Audits and restructures documentation into the Diátaxis modes — tutorials, how-to guides, reference and explanation — without breaking links. |  |
| [`figpress-apps`](https://github.com/nstarman/figpress/tree/figpress-apps/v2026.12.10/packages/figpress-apps/skills/figpress-apps) | Builds an interactive webapp for a scientific paper with figpress-apps: exports the paper's arrays, ports the per-interaction science to tested JavaScript, composes linked views, and publishes a static site plus a single archivable HTML file that also runs in notebooks. | [nstarman/figpress](https://github.com/nstarman/figpress) |
| [`figpress-apps-upgrade`](https://github.com/nstarman/figpress/tree/figpress-apps/v2026.12.10/packages/figpress-apps/skills/figpress-apps-upgrade) | Moves a figpress-apps webapp to a newer figpress-apps version by applying the changelog's migration notes in order, then rebuilds and re-checks that the app still reproduces the paper's numbers. | [nstarman/figpress](https://github.com/nstarman/figpress) |
| [`graphify-setup`](graphify-setup/) | Wires graphify into a repository with the code graph committed, rebuilt on every commit and merged without conflicts, and documented where both contributors and coding agents will find it. |  |
| [`hybrid-compute`](hybrid-compute/) | Splits a research project between a laptop and a Slurm cluster: edit locally, run jobs on the cluster, and sync code and results through a private git repo. Ships profiles for MIT's Engaging and subMIT, Stanford's Sherlock and IAIFI's Cannon allocation. |  |
| [`quarto-revealjs`](https://github.com/nstarman/quartz-deck/tree/main/skills/quarto-revealjs) | Builds Quarto reveal.js presentations that work offline for good: one self-contained HTML file plus a PDF, with math, Plotly figures, speaker notes and embedded interactive apps, and a tested guide to which reveal.js features Quarto supports and how to write them. | [nstarman/quartz-deck](https://github.com/nstarman/quartz-deck) |
| [`quax`](https://github.com/nstarman/quax/tree/main/skills/quax) | Writes, reviews and debugs JAX code that uses quax: custom array-like types such as physical units, sparse and low-rank arrays, quaxify, and the dispatch rules that make them work. | [nstarman/quax](https://github.com/nstarman/quax) |
| [`syw-adopt-overleaf`](syw-adopt-overleaf/) | Moves an existing paper, with a live Overleaf project and a private git repository, into a fresh showyourwork repository: backup first, regenerated figures and numbers compared against the old PDF, every irreversible step approved by the author, and the old history kept private. |  |
| [`syw-overleaf-dropbox`](syw-overleaf-dropbox/) | Guides writing a paper with showyourwork and Overleaf, using the Dropbox copy of the Overleaf project as the local text mirror: where to edit text versus code, how a build pushes figures and numbers, and the stalls and silent non-builds to expect. |  |
| [`syw-site`](https://github.com/nstarman/syw-site/tree/v2026.11.01.1/skills/syw-site) | Adds a docs site to a showyourwork paper: its numbers, figures and interactive figpress-apps webapps, built by the paper's own pipeline and published at nstarkman.space with the website's layout, kept private until arXiv. | [nstarman/syw-site](https://github.com/nstarman/syw-site) |
| [`syw-site-upgrade`](https://github.com/nstarman/syw-site/tree/v2026.11.01.1/skills/syw-site-upgrade) | Moves a paper's docs site to a newer syw-site release by applying the changelog's migration notes in order, refreshing the scaffold, rebuilding and checking that the site still shows the paper's numbers. | [nstarman/syw-site](https://github.com/nstarman/syw-site) |
| [`syw-zenodo-cache`](syw-zenodo-cache/) | Keeps a showyourwork paper's Zenodo cache usable as the repository changes: which cache entry a build reads, inputs that should not be in a cached rule's key, re-uploading an output without recomputing it, and publishing the cache with its metadata intact. |  |
| [`unxt`](https://github.com/GalacticDynamics/unxt/tree/main/skills/unxt) | Writes, reviews and debugs code that uses unxt quantities in JAX: units, dimensions and unit systems, conversions, and passing quantities through JAX and quax transformations. | [GalacticDynamics/unxt](https://github.com/GalacticDynamics/unxt) |
<!-- skills:table:end -->

## Installing

<!-- skills:install:start -->
**Claude Code** — add this repository as a plugin marketplace once, then install any skill by name
(skills in other repositories install from there, at the version listed):

```text
/plugin marketplace add nstarman/skills
/plugin install <name>@nstarman-skills
```

**claude.ai** — download `<name>.zip` from the
[latest release](https://github.com/nstarman/skills/releases/latest) and upload it under Customize → Skills.

**By hand** — copy the skill's folder (its link in the table above) into `~/.claude/skills/`, or into
a project's `.claude/skills/` for that project only.
<!-- skills:install:end -->

The skills' bundled scripts are standard-library Python 3 or Bash. To add or register a
skill, see [AGENTS.md](AGENTS.md).

## Credits

The `diataxis` skill follows [Diátaxis](https://diataxis.fr) by Daniele Procida,
and quotes it briefly; Diátaxis is licensed
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
