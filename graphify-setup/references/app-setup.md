# Creating the bot App and its secrets

Read this at step 10 when the repository has no way to open a bot pull request (case 3 there). It
is the click-by-click part: what the runbook cannot say in a paragraph, and where it went wrong
when it was done for real.

## One App per owner, not one App per fleet

An App made under a personal account has **Where can this be installed: Only on this account** by
default, and that setting means exactly that: its owner's personal repositories, never an
organization's. So a fleet that spans a personal account and an organization needs **two Apps**,
each owned by the account its repositories live under. The alternative, switching the personal App
to "Any account" and installing it on the organization, lists it publicly under a personal name for
the sake of one fewer key; two private Apps are the cleaner trade.

Create each at `https://github.com/settings/apps/new`, or for an organization
`https://github.com/organizations/<org>/settings/apps/new`:

- a name that is unique across all of GitHub (`<owner>-graphify-drift` worked);
- **Webhook: Active unticked.** The job reads nothing from events;
- **Repository permissions: Contents and Pull requests, both Read and write.** Metadata read-only is
  added for you. Nothing else;
- installable **only on this account**.

The App ID is on the App's settings page after creation. It is not a secret.

## The private key

Generating it is a browser download of a `.pem`, so a person does it. Put the file in a password
manager item beside the App ID, delete the downloaded copy, and name the item after the App so two
keys cannot be mixed up. Nothing in a pull request or a shell history should ever hold the key.

## Install it, and check what it was installed on

The install page defaults to **All repositories**, which gives the App write access to every
repository the owner has, including ones created later and forks. Choose **Only select
repositories** and pick the ones that run the job. Two traps seen in practice:

- the page reset itself to "All repositories" once between visits, so check the radio again before
  clicking **Install**;
- the picker closes after every pick, and a search for a short name matches its siblings
  (`galax` also finds `galax-benchmarks` and `galax.inference`), so pick the exact entry.

After installing, the installation page lists the repositories it covers. Read that list, not the
picker.

## The secrets

`GRAPHIFY_APP_ID` and `GRAPHIFY_APP_PRIVATE_KEY`, the same two names in every repository.

- **A repository under a personal account** cannot read an organization secret: set them on the
  repository, `gh secret set <NAME> --repo <owner>/<repo>`.
- **An organization's repositories** share one pair, visible to only the repositories that need it:
  `gh secret set <NAME> --org <org> --visibility selected --repos a,b,c`. Setting an organization
  secret needs the `admin:org` scope, which the default `gh` login lacks; the person runs
  `gh auth refresh -h github.com -s admin:org` once and approves it in the browser.

Set the App ID with `--body`. For the key, **do not pipe it**:

```bash
# wrong: if `op read` fails, gh reads an empty stdin and still reports success
op read 'op://<vault>/<item>/<file>.pem' | gh secret set GRAPHIFY_APP_PRIVATE_KEY --repo <owner>/<repo>

# right: `&&` stops at the failure, so nothing is set
key="$(op read 'op://<vault>/<item>/<file>.pem')" && gh secret set GRAPHIFY_APP_PRIVATE_KEY --repo <owner>/<repo> --body "$key"
```

That first form went wrong in practice twice over: a literal `<vault>` placeholder made `op read`
fail, and `gh secret set` created the secret anyway, empty. `gh secret list` shows only a name and a
time, so an empty secret looks configured; the weekly job would then fail at the token step with an
unclear error instead of a plain "secret missing". After setting, check the **time** moved, and
remember `op://` references reject parentheses in an item title. 1Password's "Copy Secret
Reference" gives the exact string.

## A repository that already has a bot App

If the repository already mints a token from a release or automation App (one repository read
`RELEASE_APP_ID` and `RELEASE_APP_PRIVATE_KEY`), the job works as it stands. Switching it to the
shared names is a two-line change to the secret names and the comment above them, and keeps the
release bot's key out of the graph job. Other workflows keep their own secrets.

## Merging a pull request that changes the workflow

- A commit made through the API (`gh api .../contents`) is **unverified**. Under a
  `required_signatures` ruleset, squash-merge: GitHub signs the squash commit that lands, and the
  unsigned branch commit never does.
- The author cannot approve their own pull request. Where a ruleset requires an approving review
  and nobody else can give one, the only way through is an administrator bypass, which is the
  repository owner's call, not the agent's.

## Check

The first dispatch after the merge should pass **Mint a GitHub App token**. If it fails there, the
App is not installed on this repository, or the secret is not visible to it, or its value is empty.
