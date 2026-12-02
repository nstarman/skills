# Stanford Sherlock

Read with `SKILL.md`, which has the workflow. This file is only what Sherlock does differently.

Placeholders: `<sunet>` your SUNet ID, **all lower case** (logins are case-sensitive) · `<alias>` the
SSH host alias (`sherlock` below) · `<project>` a short project name · `<cluster-repo>` the clone,
`$HOME/<project>` · `<pi>` the sponsoring PI's SUNet ID. Steps marked **(you)** need a password, Duo
or a browser; Claude can't do them.

Sherlock is Stanford's shared research cluster, run by SRCC. It is free to use for sponsored
accounts; PIs can buy nodes (the `<pi>` partition) and groups can buy Oak storage. Docs:
<https://www.sherlock.stanford.edu/docs/>. This profile was written from those pages and checked on
one login. Items marked **unconfirmed** were not on them; check them and correct this file.

**Sherlock is not approved for HIPAA, PHI, PII or other high-risk data.** The login banner says so.
Never put such data in the project.

## Rules specific to Sherlock

These come on top of `SKILL.md`. Breaking the first two can get the account suspended.

- **Never extend the life of files on `$SCRATCH` or `$GROUP_SCRATCH`.** Scratch deletes files whose
  *content* has not changed for 90 days. `touch`, reading, renaming and `chmod` don't reset the clock
  and are not a workaround. Any job, script or cron that rewrites, copies or refreshes files to dodge
  the purge is a policy violation, "whether it runs once or on a recurring schedule", and the account
  is suspended on the first occurrence. Copy results you want off scratch, and let the rest go.
- **No SSH server of your own on any node**, including localhost-only ones and ones in containers.
  That rules out VS Code server tunnels and `sshd` in a job.
- **Login nodes are for editing, `git`, small transfers, `sbatch`/`squeue`/`sacct`.** Limits are
  enforced and processes over them are killed (the CPU, memory and time numbers are **unconfirmed**).
  So: no `uv sync` or `pip install` there (create environments in a `dev` job or `sh_dev`, as the
  docs say), no recursive `du` or `find` over `$OAK`, `$SCRATCH` or a big tree (use `sh_quota`, or run
  it in a job), no `nohup` or `screen` for long work, no coding agents (SRCC recommends against
  running them on login nodes; keep Claude on the local machine and run commands over `ssh`).
- **Big transfers go through the data transfer node** (`dtn.sherlock.stanford.edu`), not the login
  node. See Storage.
- **Write job I/O to `$SCRATCH`**, not `$HOME` or `$GROUP_HOME`.
- **Read the login banner and `sh_quota` output on each connect.** They carry warnings (a full group
  home, an unmounted `$OAK`, maintenance).
- **Support:** srcc-support@stanford.edu, "Sherlock" in the subject, with job IDs and error text.
  Writing to them, or asking for quota, is the user's job. Publications should acknowledge Sherlock
  (suggested wording is on the docs home page).

## Connecting

Password **and** Duo, every time. **Public-key SSH is not supported**, so there is no key to put in a
1Password agent and no `BatchMode` login from cold. The way round it is a ControlMaster socket: the
user opens one connection by hand (password + one Duo approval), and every later `ssh`, `scp` and
`rsync` reuses it for the `ControlPersist` window.

1. Check: `ssh -O check sherlock`.
2. If "Master running": run everything as `ssh -o BatchMode=yes sherlock '<cmd>'`.
3. If not, **ask the user** to run `ssh sherlock` in their own terminal and approve Duo. There is no
   reconnect helper (compare `engaging.md`): the password prompt can't be handed to Claude. Tell the
   user first that a socket is needed, with a push notification if your harness has one.

Never run `ssh -O exit sherlock` (it kills the user's shared socket) and never plain `ssh sherlock`
without `BatchMode=yes` (it hangs on the password or Duo prompt). Don't retry a refused login:
repeated failures block the IP for a few minutes.

Duo's menu lists only the devices enrolled on the SUNet ID (`1` is Duo Push). An **empty** menu
means no device is enrolled: **(you)** enroll Duo Mobile at <https://accounts.stanford.edu> (Two-Step
Management); without a device, Stanford's fallback is a one-time bypass code or the IT Service Desk.

**Failure messages**, read before doing anything:

- `Permission denied` on the password: wrong password, **or the SUNet ID has capitals**. Check
  `ssh -G sherlock | grep ^user`.
- `Connection refused` after bad passwords: a temporary IP block. It clears in a few minutes; the
  Stanford VPN gives a different IP.
- A password prompt under `BatchMode`: the socket is gone. Ask the user to reconnect.
- `Access denied by pam_slurm_adopt: you have no active jobs on this node`: ssh to a compute node
  works only while you have a job there. `srun --jobid=<id> --overlap --pty bash` (user only).

On macOS, unmount any SSHFS volume before sleep: it can reconnect with bad credentials and get the IP
banned.

### `~/.ssh/config` (local machine)

```
Host sherlock
  HostName login.sherlock.stanford.edu
  User <sunet>
  ControlMaster auto
  ControlPath ~/.ssh/cm-%C          # %C keeps the path short enough for a macOS unix socket
  ControlPersist 8h

Host sherlock-dtn                   # data transfer node: scp/sftp/rsync/Globus only, no shell
  HostName dtn.sherlock.stanford.edu
  User <sunet>
  ControlMaster auto
  ControlPath ~/.ssh/cm-%C
  ControlPersist 8h
```

`login.sherlock.stanford.edu` is a load-balanced alias, and a socket pins every call to the node it
opened on. That is fine; just don't rely on processes surviving there (see Rules). The DTN needs its
own password and Duo approval, once per `ControlPersist` window, so the user opens it only when a
large transfer is coming. Don't pin a specific `lnNN` login host.

### Account

**(you)** A Sherlock account needs a Stanford SUNet ID and a sponsoring PI: the PI requests access
via the SRCC page, and the user then logs in. Duo must be enrolled on the SUNet ID first.

## Storage

Use the env vars, not literal paths. `sh_quota` shows usage.

| Variable | Quota | Backed up | Purged | Use |
|---|---|---|---|---|
| `$HOME` | 15 GB | yes | no | the project clone (code, small figures), dotfiles |
| `$GROUP_HOME` | 1 TB, **shared with the group** | yes | no | check `sh_quota` first: it may be nearly full |
| `$SCRATCH` | 100 TB, 20 M inodes | no | **90 days** | job I/O, big outputs, checkpoints, the `.venv` |
| `$GROUP_SCRATCH` | 100 TB, 20 M inodes | no | **90 days** | the same, shared with the group |
| `$L_SCRATCH` | ~150 GB node-local SSD | no | at job end | temporary files in a job (`$L_SCRATCH_JOB`) |
| `$OAK` | purchased | no | no | long-term data, if the group bought it; **opt-in, not backed up** |

- **Purge:** files whose content hasn't changed in 90 days are deleted, continuously (not on a
  schedule). Copy off what matters when a run ends; see the first rule above.
- **A partly purged tree fails quietly.** Files in `$SCRATCH` that were read but never rewritten
  (a `.venv`, an input cache) disappear while the run still works. After more than ~60 idle days,
  rebuild the environment instead of trusting it.
- **`$OAK`:** jobs may read and write it, but SRCC recommends staging from `$OAK` to `$SCRATCH` and
  running there. Treat shared project data on `$OAK` as read-only unless told otherwise. The login
  banner may say `OAK is not available`; check `ls $OAK` before relying on it.
- **Transfers:** `rsync`, `scp` and `sftp` to `sherlock-dtn` for anything large; the DTN lands in
  `$SCRATCH` by default, so give a full path for `$HOME`. The DTN has no shell, so
  `scripts/sync_data.sh push` can't `mkdir` there: create the folder through the `sherlock` alias
  first, then pass `sherlock-dtn`. Globus ("SRCC Sherlock" and "SRCC Oak" endpoints) is the other
  route for bulk data. Small `git` traffic stays on the login node.

### Layout for the daily loop

- **Clone in `$HOME`** (not purged, snapshotted): `git clone github-<project>:<owner>/<repo>.git $HOME/<project>`.
  Only code and small result files live there.
- **Jobs write big outputs to `$SCRATCH/<project>/`**, and the repo's experiment folders hold only
  what `push_results.sh` should commit.
- **Environment on `$SCRATCH`**, built by a `dev` job, never on the login node:

  ```bash
  ml uv python/3.12.1                      # versions pinned; check `ml spider uv python`
  export UV_PYTHON=$(which python3)
  export UV_CACHE_DIR=$SCRATCH/.cache/uv
  export UV_PROJECT_ENVIRONMENT=$SCRATCH/<project>/venv
  export UV_LINK_MODE=copy                 # cache and venv are on one filesystem, but be explicit
  uv sync --frozen
  ```
  Put those exports and `ml` lines in every job script. Use `uv run` or the venv's `python`; don't
  `pip install` on top of it. Do not install uv with `curl`: the module is the supported route.
- Many concurrent jobs reading one venv put heavy I/O on its filesystem; on `$SCRATCH` (Lustre) that
  is fine. If a job imports a very large stack, copy the venv to `$L_SCRATCH_JOB` first.

**Outbound internet and GitHub are unconfirmed.** The docs don't say whether login or compute nodes
can reach github.com or PyPI. Test from a `dev` job and note the result here. If compute nodes have
no outbound access, `uv sync` has to run where there is access (a `dev` job or `sh_dev`), and
production jobs must not download anything. `git pull` and `git push` are fine on the login node.

Startup files: keep `~/.bashrc` light. Conda auto-activation (`conda config --set auto_activate_base
false`) or `PATH` entries on slow storage can make Slurm fail to read your environment; the job is
then held as `(user env retrieval failed requeued held)` and `scontrol release <jobid>` frees it.
Check with `time bash -i -c true`.

## Partitions and caps

Limits are from the docs at the time of writing; `sh_part` prints the live ones, including job-count
limits.

| Partition | Max wall | Use |
|---|---|---|
| `dev` | 2 h | short tests and environment builds, **including a small MIG GPU** — the short-test partition `SKILL.md` refers to. Per-user cap about 4 cores + 2 GPUs (the docs also quote 2 cores + 8 GB; read `sh_part`) |
| `normal` | 2 days (7 with `--qos=long`) | CPU work; default partition |
| `gpu` | 2 days | **GPU work.** 4 or 8 GPUs per node, **16 GPUs per user** |
| `bigmem` | 1 day | jobs over 256 GB |
| `owners` | 2 days | other owners' idle nodes, **preemptible**, includes GPUs |
| `<pi>` | 7 days | the PI's own partition, if they bought nodes |

- **Always pass `--time`.** The default is short, and an accurate limit lets backfill slot the job
  into a gap.
- **Request only what the code uses** (`-c`, `--mem`, `-G`), and profile with `seff`, `sacct`, `ruse`
  (`ml system ruse`) and `nvtop` (`ml system nvtop`). GPU nodes are scarce and shared.
- **Pack, don't flood.** Per-user and per-account queue limits exist (`MaxSubmitJobsPerUser`, numbers
  unconfirmed, see `sh_part`), and the docs ask for packing many short tasks into one job (an array
  whose tasks each run several items with `srun -n 1 ... &` and `wait`) rather than hundreds of
  tiny jobs.
- **Interactive shells** (`sh_dev -c 4 -m 8GB -g 1 -p gpu`) are for the user. Claude submits batch
  jobs.

### GPUs

A GPU job in `run_modes.sh` terms:

```bash
#SBATCH -p gpu
#SBATCH -G 1                  # --gpus; this site's docs use -G, not --gres. GPUs MUST be requested explicitly
#SBATCH -c 8                  # CPUs per GPU: size from the code, the GPU idles if the host is starved
#SBATCH --mem=32GB
#SBATCH -t 04:00:00
```

- Related options: `--gpus-per-node`, `--gpus-per-task`, `--cpus-per-gpu`, `--mem-per-gpu`. A `gpu`
  job with no GPU request is rejected (`Job violates accounting/QOS policy`).
- **Pick the card with a constraint:** `-C GPU_SKU:<name>`, `-C GPU_MEM:<size>`, `-C GPU_GEN:<gen>`.
  The docs' example lists only old cards (P40, P100). The live list is
  `node_feat -p gpu | grep GPU_`; **run it and record the SKUs here**. An impossible constraint is
  rejected at submit.
- **Compute mode is exclusive by default.** `--gpu_cmode=shared` lets several processes share a card.
- **CUDA:** no CUDA module name was on the pages read (**unconfirmed**; `ml spider cuda`). A Python
  environment whose wheels bundle CUDA (for example `jax[cuda12]`, PyTorch) needs only the driver.
  Print `nvidia-smi -L` and the library's device list on the first lines of every GPU job log, so a
  silent CPU fallback shows up at once.
- **Pilot on `dev` with `-G 1`** (a small MIG slice, not a full card), then size the real job on
  `gpu`. Time per step on a MIG slice is not the time on a full GPU.
- **Preemptible runs on `owners`:** only for checkpointed jobs, with `--requeue`; a preempted job is
  killed and requeued, so write checkpoints to `$SCRATCH` and resume from them. Do not refresh them
  to dodge the purge. `--qos=high_p` works only in owner partitions.
- **Check the GPU was used.** `seff` doesn't show GPU load; sample `nvidia-smi` into the job log every
  few minutes. An allocated card that sits idle is still billed against fair share.

**Fair share** (check live values; sites retune them): priority is job age, requested resources,
partition, and fair share, which is the one that differs between users. Fair share is lowered by
recent **CPU and GPU hours** and decays over time (half-life **unconfirmed**; check with
`scontrol show config | grep ^Priority`). The "screen, then expand" rule in `SKILL.md` matters more
here than on a CPU cluster.

## Site-specific breakage

- **No key login means no unattended reconnect.** A socket that dies overnight (or when the laptop
  sleeps and the network changes) stops every `ssh`, `rsync` and watcher until the user reopens it by
  hand. Tell the user before a long watch. The jobs keep running. **Commit signing** still uses the
  local 1Password agent.
- **A watcher is polling a shared scheduler.** No rate limit is documented (**unconfirmed**), so keep
  `scripts/watch_jobs.sh` at 5 minutes or more between checks, and use one `squeue --me` per check.
- **Scratch purge:** see Storage. A resumed job that finds its checkpoint or venv gone has hit it.
- **Different clusters, different speeds:** size `--time` from a pilot on this cluster.
- Node features, partition limits and the CUDA story change as nodes are added; when `sh_part` or
  `node_feat` disagrees with this file, trust the cluster and fix the file.

## End of the project phase

Revoke the deploy key in the repo settings. Copy what you need off `$SCRATCH` (it is purged, not
yours to keep) and delete the rest, including the venv. The clone in `$HOME` counts against 15 GB;
remove it when the project ends.
