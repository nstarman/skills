# IAIFI Cannon (Harvard FASRC)

Read with `SKILL.md`, which has the workflow. This file is only what IAIFI's share of Harvard's Cannon
cluster does differently.

Placeholders: `<user>` your FASRC username (not an email address, not a Harvard Key) · `<alias>` the
SSH host alias (`iaifi-cannon` below) · `<project>` a short project name · `<labdir>` the user's own
folder in the lab storage: the `<user>` subfolder of the `Users` folder inside
`/n/holystore01/LABS/iaifi_lab` · `<cluster-repo>` the clone, `<labdir>/<project>` ·
`op://<vault>/<item>` the 1Password item that holds the FASRC password and the OpenAuth token. Steps marked **(you)** need a password, a
one-time code or a browser; Claude can't do them.

Cannon is run by Harvard FAS Research Computing (FASRC). IAIFI bought nodes on it, so IAIFI members
get a lab account (`iaifi_lab`), lab-owned GPU partitions and lab storage on top of the public
cluster. Docs: <https://docs.rc.fas.harvard.edu/>. This profile was written from IAIFI's own
"Cannon Resources for Investigators" document (dated May 2024) and from the FASRC pages as they stood
in December 2026. Items marked **unconfirmed** were on neither or disagree between them; check them on
the first login and correct this file.

## Rules that bite here

- **IAIFI resources are for IAIFI work.** Submit under `iaifi_lab` only for work the user says is
  IAIFI-related. If the project isn't, ask before using the account.
- **Papers that used IAIFI compute must acknowledge IAIFI, with its grant number.** Take the wording
  from IAIFI's published acknowledgment text, not from memory.
- **Never refresh files on scratch to dodge the purge** (touching, copying, rewriting). Move what
  matters to the lab directory.
- **Lab storage is not backed up and not snapshotted.** Git is the backup for code and small results.
  Anything big that exists only there gets pulled to the local machine or another disk.
- **Support is the user's.** FASRC and IAIFI's computing committee are contacted by the user, never by
  Claude: a ticket for a missing directory, a group request, more quota. Offer a short draft.

At the first login of a session, run `ls /etc/agents /etc/motd 2>&1 | head`. Some FASRC clusters
install rules for automated tools (Sherlock does, as `/etc/agents/AGENTS.md`). **Unconfirmed** for
Cannon. If such a file exists, read it and follow it where it disagrees with this profile.

## Connecting

Password **and** a 6-digit OpenAuth code. FASRC runs its own two-factor system (not Harvard Key, not
Duo). Key-only login exists but only from a Harvard network or the FASRC VPN; from anywhere else a key
still needs the code. So the working recipe is the same as on Sherlock: a ControlMaster socket. The
user opens one connection by hand (password + code), and every later `ssh`, `scp` and `rsync` reuses
it for the `ControlPersist` window.

1. Check: `ssh -O check iaifi-cannon`.
2. If "Master running": run everything as `ssh -o BatchMode=yes iaifi-cannon '<cmd>'`.
3. If not, **ask the user** to run `ssh iaifi-cannon` in their own terminal. There is no reconnect
   helper: the password and the code can't be handed to Claude. Tell the user first that a socket is
   needed, with a push notification if your harness has one.

Never run `ssh -O exit iaifi-cannon` (it kills the user's shared socket) and never plain
`ssh iaifi-cannon` without `BatchMode=yes` (it hangs on the password prompt). Don't retry a refused
login.

**(you)** Where the credentials live: one 1Password item, `op://<vault>/<item>`, with the FASRC
username and password, and the OpenAuth token added as the item's one-time password (scan the QR code
when FASRC's OpenAuth page offers it, so 1Password holds the seed). To open the socket, copy the
password from the item and the current code from its one-time-password field (or
`op item get <item> --otp`). The code changes every 30 s: if a wrong password sends you back to the
prompt, wait for a fresh code, because a reused one is refused.

**Failure messages**, read before doing anything:

- The password prompt comes back again and again with the right password: the account has no cluster
  access or no home directory yet. **(you)** Add cluster access in the FASRC account portal, or file
  a ticket. Not a typo.
- `Permission denied` after a fresh code: wrong password, or the code was already used once. Wait,
  then the user retries by hand, once.
- A password prompt under `BatchMode`: the socket is gone. Ask the user to reconnect.
- The 1Password agent asks to approve an ssh key on this host: the config below stops that; if it
  appears, the `Host` block is being skipped (`ssh -G iaifi-cannon | grep -i identityagent`).

### `~/.ssh/config` (local machine)

```
Host iaifi-cannon
  HostName login.rc.fas.harvard.edu
  User <user>
  IdentityAgent none                                    # no key is installed here; don't offer agent keys
  PreferredAuthentications keyboard-interactive,password
  ControlMaster auto
  ControlPath ~/.ssh/cm-%C                              # %C keeps the path short enough for a macOS socket
  ControlPersist 8h
  ServerAliveInterval 60
```

`login.rc.fas.harvard.edu` is a round-robin of login nodes in Boston and Holyoke, and a socket pins
every call to the node it opened on. Don't pin a node. On the Harvard VPN a key works without a code:
add the key to 1Password and drop the two lines above if the user prefers that. **Unconfirmed** for
this project; ControlMaster itself is plain OpenSSH and is expected to work.

### Account

**(you)** FASRC account first, then IAIFI:

1. Be an IAIFI member (investigator or fellow; others ask their advisor).
2. No FASRC account yet: request one on the FASRC site and pick the IAIFI-designated approver named in
   IAIFI's document. Already have one: join the `iaifi_lab` group in the FASRC add-grants portal, then
   ask FASRC by ticket to add you to the IAIFI fairshare, copying the IAIFI committee contact.
3. Read FASRC's "customs and responsibilities" page.
4. Fellows only: request the `iaifi_priority_slurm` grant in the portal. The partition you then name
   in a job is `iaifi_gpu_priority`.

If the user has more than one lab on Cannon, **every job must say `--account=iaifi_lab`**, or it is
charged to the other lab.

## Storage

| Path | Quota | Backed up | Use |
|---|---|---|---|
| `/n/home<NN>/<user>` | 100 GB per user | daily snapshots, 2 weeks | login files, nothing else |
| `<labdir>` | 50 TB for all of IAIFI, 5 TB per user | **no** (redundant disks only) | the project clone, environments, data, results |
| `/n/netscratch/iaifi_lab/...` | 100 TB for all of IAIFI | no | heavy I/O; purged by age |

- **Home is small.** Package managers default to it (`~/.cache/uv`, `~/.conda`, `~/.julia`). A full
  home blocks logins. Point every cache at the lab directory (below).
- **The user directories may not exist.** If `<labdir>` is missing,
  the user files the ticket. Over about 2 TB, the user tells the IAIFI committee first.
- **Scratch is purged by age.** IAIFI's document says 90 days; FASRC's pages announced 60 days from
  7 December 2026. Treat 60 as the rule. Don't keep an environment or the only copy of anything there.
- **Both `/n/holystore01` and `/n/netscratch` have had stalls** that kill jobs checkpointing into
  them. Writing results every 5–10 minutes to the lab directory is fine; heavier I/O goes to node-local
  `/scratch` for the duration of the job, copied out at the end.
- IAIFI's document says the lab has no `/n/holylabs` directory, while FASRC's general pages now give
  every lab one. Trust IAIFI's paths until `ls /n/holylabs/LABS/iaifi_lab` says otherwise.

### Layout for the daily loop

`<cluster-repo>` is under `<labdir>`. Set the caches there (with `<labdir>` written out), in `~/.bashrc` on the cluster and
in every job script:

```bash
export UV_CACHE_DIR=<labdir>/.cache/uv
export UV_PYTHON_INSTALL_DIR=<labdir>/.local/share/uv/python
```

Install uv pinned to the local version (`setup.md`, section 3). Job scripts call it by full path.
Bulk data moves with `scripts/sync_data.sh` (rsync over the open socket). Transfers between clusters,
or to collaborators, go through Globus, as IAIFI's document recommends.

## Partitions and caps

Lab-owned, from IAIFI's document (May 2024; **unconfirmed**: node counts and limits, run
`scontrol show partition iaifi_gpu` and `sacctmgr show qos format=Name,MaxWall,MaxTRESPU` on the first
login and write the real caps here):

| Partition | Nodes | Per node | Use |
|---|---|---|---|
| `iaifi_gpu` | 4 | 64 cores, 8 GB per core, 4 × A100 80 GB | the default for IAIFI GPU work; first come, first served among members |
| `iaifi_gpu_priority` | 4 | same | fellows only |
| `iaifi_gpu_requeue` | 8 | 64 cores, 4 GPUs | lab nodes lent out; preemptible |

Public partitions (FASRC, December 2026): `sapphire` and `shared` for CPU, 3 days; `gpu` (A100 40 GB)
and `gpu_h200`, 3 days; `gpu_requeue`, 3 days, preemptible; `test` (12 h, 5 jobs, 112 cores) and
`gpu_test` (12 h, 2 jobs, MIG slices) for short checks. `test` and `gpu_test` are **not charged
fair share**: use them for the pilot and the smoke test. Public partitions are shared with the whole
university and queue for longer.

**Which one:** GPU work goes to `iaifi_gpu`: IAIFI's fair share is raised so that running there
continuously costs the lab its usual share, and nothing else is as cheap. Work that can checkpoint
every few minutes may use `gpu_requeue` or `iaifi_gpu_requeue` for more throughput. CPU work goes to
`shared`/`sapphire`, or to `iaifi_gpu` only when it needs the node.

```bash
#SBATCH --account=iaifi_lab
#SBATCH -p iaifi_gpu
#SBATCH --gpus=1                # GPUs must be requested; a node has 4, so ~16 cores per GPU
#SBATCH -c 8
#SBATCH --mem=32G               # from MaxRSS history; --mem=0 takes the whole node (exclusive)
#SBATCH -t 04:00:00             # realistic, not the maximum
#SBATCH -J <descriptive-name>
#SBATCH -o slurm/logs/%x-%j.out
#SBATCH --open-mode=append      # keeps the log across a requeue
#SBATCH --signal=USR1@60        # a warning the job can catch and checkpoint on
```

A specific card: `--gpus=nvidia_a100-sxm4-80gb:1`, or `--constraint=<tag>` (list in FASRC's running
jobs page). On a requeue partition add `--requeue`, make the job restart from its last checkpoint, and
zero any file it appends to at start.

**Lab-owned preempts public.** When IAIFI members submit to `iaifi_gpu`, public `gpu_requeue` jobs on
those nodes are killed within about 30 s. That is by design. Jobs on `iaifi_gpu_requeue` are the ones
IAIFI's own members can kill, including the user's colleagues.

**Fair share** (check the live values; sites retune them): FASRC computes it per lab, with a 3-day
half-life (`PriorityDecayHalfLife`), so one member's usage lowers the whole lab's score. Look at both
levels: `sshare -l -A iaifi_lab -u $USER`. Inside `iaifi_gpu` there is no priority difference between
members, so the score matters little there and a lot on the public partitions. A job pending longer
gains age priority up to 3 days. `squeue -u $USER --start` and `sbatch --test-only` give start
estimates; `sinfo -p iaifi_gpu` counts requeue jobs as busy, so compare with `squeue -p iaifi_gpu` to
see what IAIFI members actually use.

## Monitoring

`scripts/watch_jobs.sh` works over the open socket. Keep the interval at 5 minutes or more. FASRC asks
users not to hammer the scheduler (**unconfirmed** whether there is a hard rule). For a quick
interactive session: `salloc -p iaifi_gpu --gpus=1 -c 8 --mem=32G -t 01:00:00` from the login node;
FASRC also offers a JupyterHub and a virtual desktop through its web portal.

## Site-specific breakage

- **No key login means no unattended reconnect.** A socket that dies overnight, or when the laptop
  sleeps and the network changes, stops every `ssh` and `rsync` until the user reopens it by hand.
  The jobs keep running. Commit signing still uses the local 1Password agent.
- **A job that checkpoints to scratch can die when the filesystem stalls.** See Storage.
- **Docs disagree with the nodes.** FASRC says its own pages are often out of date. Trust
  `scontrol show node <name>` and `spart` over this file, and fix the file.
- **Different clusters, different speeds:** size `--time` from a pilot on this cluster, on the
  partition the batch will use.

## Beyond Cannon

IAIFI's documents list what else a member may use: NSF ACCESS credits (an "Explore" project is a short
form and roughly 7 000 GPU-hours, exchanged for time on PSC Bridges-2, SDSC Expanse or NCSA Delta, each
with its own username and its own login), MIT's ORCD systems (Engaging has a profile here; subMIT too),
Northeastern and Tufts clusters through a collaborator, and DOE allocations (NERSC, INCITE, ALCC).
Each needs its own profile when it is first used.

## End of the project phase

Revoke the deploy key in the repo settings. Squash the result commits (`SKILL.md`). Copy results you
still need off the lab directory (it has no backup) and delete the clone, the environment and the uv
cache: they count against the user's 5 TB and IAIFI's 50 TB. Leave nothing in scratch.
