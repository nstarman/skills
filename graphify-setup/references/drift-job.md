# Settling the drift job's two dependencies

Read this at step 10. The weekly job depends on two things about the repository's shape, and the
block as written satisfies neither in a protected repository. Both are invisible until its first real
run, which cannot happen until your pull request has merged (step 13). So settle them now, by reading
the rules rather than waiting to be surprised.

## 1. A token that may open a pull request

Read it, don't guess:

```bash
gh api repos/<owner>/<repo>/actions/permissions/workflow
gh api repos/<owner>/<repo>/actions/secrets --jq '.secrets[].name'
```

Three cases, and the third is the common one in a library repository:

- `github.token` can do it: drop the app-token step.
- The repository already has an App or PAT for bot pull requests: use it.
- It does **no** bot pull requests at all and there is nothing to copy. Decide deliberately rather
  than inventing something. Wiring a fleet, create **one** App or secret per owner before the first
  repository and have every workflow read it. Committing the app-token step against secrets that do
  not exist yet is defensible (the weekly run fails loudly at that step, which is the signal it is
  unconfigured), but choose it, and say so in a comment.

[app-setup.md](app-setup.md) has the creation, install and secrets steps, and what went wrong doing
them: an App owned by a personal account cannot be installed on an organization, so a fleet that spans
both needs two; the install page defaults to **All repositories**; and `op read ... | gh secret set`
creates an empty secret when `op read` fails.

## 2. Commits that satisfy the default branch's rules

Read the ruleset, which takes two calls, because the listing does not include the rules:

```bash
gh api repos/<owner>/<repo>/rulesets
gh api repos/<owner>/<repo>/rulesets/<id>
```

Under a `required_signatures` ruleset the action pushes with plain git, so its commit is unsigned and
the pull request it opens can only ever be merged with an administrator override, with every required
check green and an approval recorded. `sign-commits: true` is the fix: it commits through the GitHub
API, so GitHub signs it, and it attributes the commit to the app, which also clears a
`require_extra_approval_for_unattributed_changes` rule. Confirm the input exists at the SHA you pin,
not just in the major version (quote the `?ref=`, or zsh eats it):

```bash
gh api "repos/peter-evans/create-pull-request/contents/action.yml?ref=<sha>" --jq .content | base64 -d | grep -n sign-commits
```

Check the ruleset for anything else a bot commit would trip. Note which **status checks** are
required: the bot's pull request has to pass them too, and a check that cannot run on a bot branch
blocks it for ever. A required **milestone check** is one, and only then does the block's optional *milestone* step
apply; where the check is absent or not required, leave that step out. Dependabot's own pull
requests are the model: see what milestone the repository gives them, and do not trust "the
highest-numbered open milestone" until it matches (it would pick an empty `v0.1.x` in one repository). Where `.x` maintenance milestones exist it picks one of those; `blocks.md` has the replacement.

## 3. The commit-message convention

Match it in the block's `commit-message` and `title`. Where a `commitizen` hook or `.czrc` validates
messages, check what it actually accepts rather than assuming: one repository on
`cz-conventional-gitmoji` rejected a plain `chore(graph):` subject and another accepted it. The
action's own commit goes through the API and escapes local hooks, but the pull-request title becomes
the squash subject.

## Is the App installed on this repository?

Organization secrets that are visible to a repository say nothing about whether the App behind them
is installed on it, and the token step fails if it is not. Read both:

```bash
gh api repos/<owner>/<repo>/actions/organization-secrets --jq '.secrets[].name'
gh api orgs/<org>/installations --jq '.installations[] | "\(.app_slug) \(.repository_selection)"'
```

The second needs organization-owner scope. An installation listed as `selected` still has to include
this repository. If the App is missing the first dispatch fails at "Mint a GitHub App token", which is
the one step nothing before the merge exercises.
