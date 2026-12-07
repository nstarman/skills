# Stanford Sherlock

Read with `SKILL.md`, which has the workflow. This file is only what Sherlock does differently.

Placeholders: `<sunet>` your SUNet ID, **all lower case** (logins are case-sensitive) · `<alias>` the
SSH host alias (`sherlock` below) · `<project>` a short project name · `<cluster-repo>` the clone,
`$HOME/<project>` · `<pi>` the sponsoring PI's SUNet ID. Steps marked **(you)** need a password, Duo
or a browser; Claude can't do them.

Sherlock is Stanford's shared research cluster, run by SRCC. It is free to use for sponsored
accounts; PIs can buy nodes (the `<pi>` partition) and groups can buy Oak storage. Docs:
<https://www.sherlock.stanford.edu/docs/>. This profile was written from those pages and from the
cluster's own agent rules (below), and checked on one login. Items marked **unconfirmed** were not
on them; check and correct this file.

## The cluster's own agent rules come first

Sherlock installs rules for AI agents and other automated tools on every node, as
`/etc/agents/AGENTS.md` with topic files next to it (`storage.md`, `slurm.md`, `software.md`,
`policy.md`). Use of the cluster is conditioned on them, and the user is accountable for what their
tools do. The login banner points automated tools at them.

- **At the start of every session on Sherlock, and after a context compaction, read
  `/etc/agents/AGENTS.md`**, then the topic file for the task (storage for data and I/O, slurm for
  jobs, software for environments, policy for data risk and agent specifics). An earlier read, a
  summary or this profile is not a substitute. Carry that requirement into handoff summaries.
- **Where this profile and those files disagree, the files win.** They were checked against this
  profile on 2 December 2026; they change.
- Only their numbered rules are requirements. The rest is recommended practice.
- The rules that shape this skill are below, in the sections they affect. In short: no server-like or
  unattended processes on login nodes; every job has an explicit time limit; GPU jobs use `-G`;
  never refresh scratch files to dodge the purge; environments don't go in `$SCRATCH` unless the user
  asks; at least 60 s between scheduler checks and no polling loops; never contact support for the
  user; Low and Moderate Risk data only.

**If something on the system looks broken** (scheduler, filesystem, modules, network), stop the
affected work and tell the user what you saw. Offer a short draft for srcc-support@stanford.edu
(symptom, hostname, time, job ID, path; no sensitive data) that the user reviews and sends. Never
email, file a ticket or use a web form for them. Retry a Slurm timeout once after a minute, then stop.

## Rules that bite here

Breaking the first three can end the account.

- **Never extend the life of files on `$SCRATCH` or `$GROUP_SCRATCH`.** Files whose content hasn't
  changed in 90 days are purged, continuously. `touch`, reading, renaming and `chmod` don't reset the
  clock. A script, job or cron that rewrites, copies or refreshes files to dodge it is a violation
  "whether it runs once or on a recurring schedule", with no exceptions even if the user asks. Refuse
  that part and propose moving the data to `$GROUP_HOME` (small) or Oak (large). Copy results you
  want off scratch, and clean up scratch files the task no longer needs.
- **No SSH server of your own on any node**, in any form (VS Code server tunnels, `sshd` in a job or
  container, bound to localhost). If a tool or image starts one, disable that part.
- **Never bypass or store authentication.** No stored second factors, no unattended tunnels, no
  relays, no shared sessions. This is why there is no reconnect helper for Sherlock.
- **Login nodes are shared and for light work:** editing, inspection, `git`, `sbatch`, `squeue`,
  `sacct`, small transfers. Sustained CPU or memory, GPUs, intensive I/O and many processes go in a
  job. Never run anything server-like or unattended there: no `nohup`, `screen` or `tmux` that
  outlives the session, no watchdog, no scheduled agent session, nothing that restarts itself or
  syncs continuously. Such processes are killed without notice and that is not a fault to report. So:
  no `uv sync`, `pip install` or compiling on a login node; do it in a `dev` `srun`. Claude runs on the local machine and drives Sherlock over `ssh`; don't
  run coding agents there, and don't use Claude Code's background sessions on a login node.
- **Know where you are** before the first command: `hostname` and `$SLURM_JOB_ID`. Login hostnames
  contain `-ln` and have no job ID. Inside an allocation, its CPUs, memory and GPUs are yours to use
  fully, and extra work that fits it belongs there instead of in a new job.
- **Only your own and your group's things.** Work in files the owner or group shared with the user.
  Don't browse other users' directories, don't go looking for readable ones, and don't scan a
  filesystem root. Inspect only your own processes (`ps -u $USER`). Stop jobs with `scancel`, never
  by killing a process on a compute node. Don't probe system configuration or shared infrastructure.
- **Data risk.** Sherlock is approved for **Low and Moderate Risk data only**, not HIPAA, PHI, PII or
  High Risk data. Before inspecting a project that may hold health records, identifiable human-subject
  data or export-controlled material, stop and ask the user for its risk classification and a
  non-sensitive description, and don't look at the records.
- **Write job I/O to `$SCRATCH`**, not `$HOME` or `$GROUP_HOME` (NFS, limited IOPS, and heavy use
  slows everyone's logins).
- **Unattended sessions** may run a bounded task to completion within the user's own allocation
  (wait for a job, fix, resubmit, stop). No supervisors, restarts or feeds of new prompts, and no
  agent session scheduled to run later (`scrontab`, `--begin`, a job that resubmits itself).
- **Don't contact support for the user.** Asking for quota or a partition is theirs to do.
  Publications should acknowledge Sherlock (wording on the docs home page).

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
repeated failures block the IP for a few minutes. Don't forward ports or leave a tunnel running.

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
  works only from a login node while you have a job there.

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
opened on. Don't pin a specific `lnNN` host. The DTN needs its own password and Duo approval, once
per `ControlPersist` window, so the user opens it only when a large transfer is coming. Never `ssh`
to the DTN from inside Sherlock.

### Account

**(you)** A Sherlock account needs a Stanford SUNet ID and a sponsoring PI: the PI requests access
via the SRCC page, and the user then logs in. Duo must be enrolled on the SUNet ID first.

## Storage

Use the env vars, not literal paths. `sh_quota` shows usage. Scope any `du`, `find` or `ncdu` to one
project directory you are authorized to use, and don't repeat recursive scans of a large tree.

| Variable | Quota | Backed up | Purged | Use |
|---|---|---|---|---|
| `$HOME` | 15 GB | yes | no | the project clone, dotfiles, a small environment |
| `$GROUP_HOME` | 1 TB, **shared with the group** | yes | no | group code, shared and large environments. **Check `sh_quota`: it may be nearly full** |
| `$SCRATCH` | 100 TB, 20 M inodes | no | **90 days** | job input and output, checkpoints, disposable caches |
| `$GROUP_SCRATCH` | 100 TB, 20 M inodes | no | **90 days** | the same, shared with the group |
| `$L_SCRATCH` | node-local SSD, size varies by node (3.5 TB on one `dev` node) | no | at job end | temporary and job-local files, `$L_SCRATCH_JOB` per job |
| `$OAK` | purchased | no | no | long-term data, if the group bought it; **opt-in, not backed up** |

- **Prefer `$L_SCRATCH_JOB`** for temporary files and job-local working data when they fit (check
  `df -h "$L_SCRATCH"` in the job); copy results out before the job ends. Save recovery checkpoints
  to shared storage during the run.
- **`$OAK`:** treat shared project data as read-only unless told otherwise. Code and scripts kept next
  to the data are fine. For I/O-heavy jobs, stage inputs to `$L_SCRATCH_JOB` or `$SCRATCH` and run
  there. The banner may say `OAK is not available`; check `ls $OAK` before relying on it.
- **Many small files hurt.** Prefer a few large files; bundle small ones (tar, HDF5, Zarr, Parquet,
  SQLite) and keep thousands of files out of one directory.
- **Transfers:** large copies *inside* Sherlock (`$GROUP_HOME`, `$SCRATCH`, `$OAK`) run in a Slurm
  job with `rsync -avP`, not on a login node. Large copies in or out go through `sherlock-dtn`
  (`rsync`, `scp`, `sftp`) or Globus ("SRCC Sherlock" and "SRCC Oak" endpoints). The DTN lands in
  `$SCRATCH` by default, so give a full path for `$HOME`. The DTN has no shell, so
  `scripts/sync_data.sh push` can't `mkdir` there: create the folder through the `sherlock` alias
  first, then pass `sherlock-dtn`. Small `git` traffic stays on the login node.

### Layout for the daily loop

- **Clone in `$HOME`** (not purged, snapshotted): `git clone github-<project>:<owner>/<repo>.git $HOME/<project>`.
  Only code and small result files live there.
- **Jobs write big outputs to `$SCRATCH/<project>/`**, and the repo's experiment folders hold only
  what `push_results.sh` should commit.
- **Environment: not in `$SCRATCH`** unless the user explicitly asks. Put a large one (CUDA, ML) in
  `$GROUP_HOME`, a small one in `$HOME` if `sh_quota` shows room. If neither has room, stop and tell
  the user; they choose, and if they ask for `$SCRATCH`, say once that files there are purged one by
  one after 90 days without modification and the environment may need rebuilding. Keep `uv.lock` in
  git: that is the record that lets you rebuild. Build it with a blocking `srun -p dev` (see Partitions), never on a login node:

  ```bash
  ml purge; ml uv python/<version>         # versions from `ml spider uv python`, not guessed
  export UV_PYTHON=$(which python3)
  export UV_PROJECT_ENVIRONMENT=$GROUP_HOME/<project>-venv    # or $HOME/..., see above
  export UV_CACHE_DIR=$SCRATCH/.cache/uv                      # disposable, reconstructible only
  export UV_LINK_MODE=copy                                    # cache and venv are on different filesystems
  uv sync --frozen
  ```
  Put the same `ml` and `export` lines in every job script. Redirect other caches (`PIP_CACHE_DIR`,
  `XDG_CACHE_HOME`, `HF_HOME`) to separate subdirectories of `$SCRATCH`. Check `ml spider <name>`
  before installing anything: an existing module comes first, then a group installation, then your
  own in `$GROUP_HOME`, then a container. No `sudo`, no system-wide installs, no unreviewed remote
  install scripts (so no `curl | sh` for uv; the module is the route). Modify a shared group
  environment only with the group's authorization.
- **Compute nodes may have limited outbound network.** Prefer to fetch sources and wheels before the
  job and have production jobs download nothing. Whether login or compute
  nodes can reach github.com or PyPI was not in the docs. **Checked from a `dev` compute node:**
  `https://github.com` and `https://pypi.org/simple/` both answered 200, and github.com port 22 was
  open (an actual deploy-key `git pull` from a job is still untested). `git pull` and `git push` are
  fine on the login node.
- **The OS is CentOS 7 (glibc 2.17)** on the login and compute nodes checked (2 December 2026). Wheels
  built for `manylinux_2_27` or newer don't install: uv reports `no wheels with a matching platform
  tag (e.g., manylinux_2_17_x86_64)`. JAX 0.11's CUDA wheels (`jax-cuda12-pjrt`) are one example;
  check other recent ML stacks the same way. The `python` module tops out at 3.12.1. The way round
  both is a container (next section).
- Keep `~/.bashrc` light: no remote sources, no `PATH` entries on slow filesystems, no conda
  auto-activation (`conda config --set auto_activate_base false`). A slow startup makes Slurm fail to
  read your environment and hold the job as `(user env retrieval failed requeued held)`;
  `scontrol release <jobid>` frees it. Check with `time bash -i -c true`.

### Old glibc: build and run inside an Apptainer container

`apptainer` is installed (`/usr/bin/apptainer`) and a stock Docker image brings a new glibc and Python.
Pull the image and build the environment in one blocking `srun -p dev` (`dev` nodes reached Docker
Hub, GitHub and PyPI):

```bash
cd $HOME/<project>
export APPTAINER_CACHEDIR=$SCRATCH/.cache/apptainer       # disposable
[ -f py.sif ] || apptainer pull py.sif docker://python:3.13-bookworm   # ~400 MB
apptainer exec --env UV_CACHE_DIR=$SCRATCH/.cache/uv,UV_LINK_MODE=copy py.sif bash -c '
  set -e; python -m venv venv; venv/bin/pip install -q uv
  venv/bin/uv pip install --python venv/bin/python -r requirements.txt'
```

- **Use the full `python:3.x-bookworm` image, not `-slim`:** the slim one has no `git`, so any
  `git+https://` requirement fails with `Git executable not found`.
- The venv lives outside the image (in `$HOME` or `$GROUP_HOME`, not `$SCRATCH`) and works only
  inside it, because it links to the container's Python. A JAX CUDA stack was 5.5 GB.
- **Run with `apptainer exec --nv --bind $SCRATCH py.sif <cmd>`.** `--nv` brings in the GPU driver.
  Apptainer passes most of the environment through but **drops `PYTHONPATH`** (and resets `PATH`): set
  `APPTAINERENV_PYTHONPATH` and `APPTAINERENV_PATH` instead. A small runner script that does the
  `cd`, these exports and the `exec apptainer ...`, with the command as its arguments, keeps job lines
  short.
- On a build node with no GPU, JAX prints `cuInit(0) failed: Unknown CUDA error 303` and falls back
  to CPU. That's expected there, not a broken install.
- Apptainer doesn't start an SSH server, but check any image that sets up remote access before using
  it (rules above).

## Partitions and caps

Discover them, don't copy them: `sh_part` lists partitions with limits and load, `sh_node_feat` lists
node features for `-C`, `scontrol show partition <name>` gives detail. The table is from the docs at
the time of writing. `--exclude` is not supported; pick hardware with constraints instead. Sherlock
has no `--account`.

| Partition | Max wall | Use |
|---|---|---|
| `dev` | 2 h | **interactive only** (`srun`, `salloc`, `sh_dev`, OnDemand): **`sbatch` is rejected**. Short tests and environment builds, **including a small A30 MIG GPU** — the short-test partition `SKILL.md` refers to, used through a blocking `srun`. Per-user cap about 4 cores + 2 GPUs (the docs also quote 2 cores + 8 GB; read `sh_part`) |
| `normal` | 2 days (7 with `--qos=long`) | CPU work; default partition |
| `gpu` | 2 days | **GPU work.** 4 or 8 GPUs per node, **16 GPUs per user** |
| `bigmem` | 1 day | jobs over 256 GB |
| `owners` | 2 days | other owners' idle nodes, **preemptible**, includes GPUs |
| `<pi>` | 7 days | the PI's own partition, if they bought nodes |

- **Every job passes `--time` explicitly.** Partition, CPUs and memory may stay at the defaults, but
  set them when the defaults don't fit.
- **Don't over-request:** no all-the-memory defaults, no GPUs for code that can't use them, no many
  cores for single-threaded code, no long wall time without a reason. For threaded code set `-c` and
  `OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK`. Profile with `seff`, `sacct`, `ruse` and `nvtop`.
- **Aggregate short tasks** so the work inside one job lasts at least 10 minutes, ideally 30 (an
  array whose tasks each run several items with `srun -n 1 ... &` and `wait`). Never pad with
  `sleep`. Queue limits exist (`MaxSubmitJobsPerUser`, numbers in `sh_part`).
- **Don't submit duplicates** because a job is pending, and don't resubmit a failed job before you
  know why. A pending reason (`Priority`, `Resources`, a QOS limit) is not a fault to fix.
- **Add checkpointing** to jobs near the partition's time limit.
- **Pilots and environment builds** run as a blocking `srun`, since `dev` refuses `sbatch`:
  `srun -J <name> -p dev -G 1 -c 2 --mem=8GB -t 00:10:00 bash script.sh > log 2>&1`. Real runs are
  `sbatch` jobs on `normal` or `gpu`. Interactive shells (`sh_dev -c 4 -m 8GB -g 1`) are for the user.

### GPUs

A GPU job in `run_modes.sh` terms:

```bash
#SBATCH -p gpu
#SBATCH -G 1                  # --gpus; GPUs MUST be requested explicitly, and the partition must have them
#SBATCH -c 8                  # CPUs per GPU: size from the code, the GPU idles if the host is starved
#SBATCH --mem=32GB
#SBATCH -t 04:00:00
```

- Related options: `--gpus-per-node`, `--gpus-per-task`, `--cpus-per-gpu`, `--mem-per-gpu`. A `gpu`
  job with no GPU request is rejected.
- **Pick the card with a constraint** only if the code needs one: `-C GPU_SKU:<name>`,
  `-C GPU_MEM:<size>`, `-C GPU_GEN:<gen>`. The live list is `sh_node_feat | grep GPU_`. An impossible
  constraint is rejected at submit. On 2 December 2026 the SKUs were `A100_PCIE`, `A100_SXM4`,
  `A30_MIG-1g.6gb` (the `dev` slice), `A40`, `H100_SXM5`, `H200_SXM5`, `L40S`, `P100_PCIE`, `P40`,
  `RTX_2080Ti`, `RTX_3090`, `TITAN_V`, `TITAN_Xp`, `V100_PCIE`; `GPU_MEM` from 6 to 141 GB; `GPU_GEN`
  of `PSC TUR VLT AMP LOV HPR`; and compute capability 6.0 to 9.0 as `GPU_CC:<n>`. Re-run it before
  relying on this list.
- **Constraints take `|` for "any of":** `-C "GPU_SKU:A100_PCIE|GPU_SKU:A100_SXM4|GPU_SKU:H100_SXM5|GPU_SKU:H200_SXM5"`
  picks the cards with strong float64 (A40, L40S and the RTX cards are weak at it). Quote the whole
  constraint.
- **Several partitions in one request:** `-p gpu,owners --requeue` starts on whichever frees first. On
  2 December 2026 `sh_part` showed 21 of 200 `gpu` GPUs idle and 674 of 1032 `owners` GPUs idle, so
  `owners` is often the fast route for checkpointed jobs (see the preemption note below).
- **Compute mode is exclusive by default.** `--gpu_cmode=shared` lets several processes share a card.
- **CUDA:** `cuda/*` modules exist (`ml spider cuda` lists the versions; load the toolchain you
  built with). The driver on the dev node was 550.163.01. A Python environment whose wheels bundle CUDA (for example
  `jax[cuda12]`, PyTorch) needs only the driver. Print `nvidia-smi -L` and the library's device
  list on the first lines of every GPU job log, so a silent CPU fallback shows up at once.
- **Pilot on `dev` with `-G 1`** through `srun` (a small A30 MIG slice, not a full card), then size
  the real job on `gpu`. Time per step on a MIG slice is not the time on a full GPU. The slice
  (`MIG 1g.6gb`, 6 GB) ran float64 GPU code correctly, so it's enough for a correctness
  check.
- **`owners` is preemptible.** Use it only if the user accepts that, with checkpoints on `$SCRATCH`
  and `--requeue`. `--qos=high_p` works only in owner partitions.
- **Check the GPU was used.** `seff` doesn't show GPU load; sample `nvidia-smi` into the job log every
  few minutes. An allocated card that sits idle is still billed against fair share.

**Fair share** (check live values; sites retune them): priority is job age, requested resources,
partition, and fair share, which is the one that differs between users. Fair share is lowered by
recent **CPU and GPU hours** and decays with a 7-day half-life. At the time of writing the weights
were Partition 2,000,000, JobSize and QOS 10,000,000, FairShare 500,000 and Age 500,000. So the partition
you pick moves priority far more than your usage does: in one check the `gpu` partition term was
20,000 against 100 on `owners`. Shares are per group account, so check `sshare` at the account level too. The "screen, then expand" rule in `SKILL.md` matters more
here than on a CPU cluster.

## Monitoring

This is where `SKILL.md` and Sherlock part ways.

- **Don't use `scripts/watch_jobs.sh` here.** The cluster says never to leave a shell loop or `watch`
  polling the scheduler, a filesystem or a log, and to wait at least 60 seconds between status checks.
- **Prefer no polling at all:** chain stages with `sbatch --dependency=afterok:<id>`, or block on
  `sbatch --wait`. Otherwise do single manual checks (`squeue --me`, then `seff`/`sacct -j <id>` when
  done), at least a minute apart, one at a time.
- A long wait is the user's to bridge; don't schedule an agent session to run later.

## Site-specific breakage

- **No key login means no unattended reconnect.** A socket that dies overnight (or when the laptop
  sleeps and the network changes) stops every `ssh` and `rsync` until the user reopens it by hand.
  The jobs keep running. **Commit signing** still uses the local 1Password agent.
- **A partly purged tree fails quietly.** Files in `$SCRATCH` that were read but never rewritten
  (an input cache, an environment someone put there) disappear while the run still works. After more
  than ~60 idle days, check and rebuild. Do not refresh anything.
- **Different clusters, different speeds:** size `--time` from a pilot on this cluster.
- **Every `ssh` command prints a banner line** (`Automated tools: read and follow /etc/agents/AGENTS.md
  ...`), plus a post-quantum key-exchange warning from newer OpenSSH clients. Filter them out of
  output you parse; the AGENTS.md read itself is still required (rules above).
- **Moving a project from another cluster without a deploy key:** rsync the working copy through the
  local machine (`rsync -az --exclude .venv --exclude .git ... <other>:<dir>/ <local tmp>/`, then on
  to `sherlock:`). Big transfers go through `sherlock-dtn` instead.
- Node features, partition limits and the CUDA story change as nodes are added; when `sh_part` or
  `sh_node_feat` disagrees with this file, trust the cluster and fix the file.

## End of the project phase

Revoke the deploy key in the repo settings. Copy what you need off `$SCRATCH` (it is purged, not
yours to keep) and clean up the rest. Remove the environment and the clone: both count against quotas
(15 GB for `$HOME`, the group's 1 TB for `$GROUP_HOME`).
