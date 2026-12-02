# Stanford Sherlock

Read with `SKILL.md`, which has the workflow. This file is only what Sherlock does differently.

Placeholders: `<sunet>` your SUNet ID · `<alias>` the SSH host alias (`sherlock` below) ·
`<project>` a short project name · `<cluster-repo>` the clone, `$GROUP_HOME/<project>` (spell out the
path in commands; the env vars are set in a login shell, not always in a `BatchMode` call) ·
`<pi>` the sponsoring PI's SUNet ID. Steps marked **(you)** need a password, Duo or a browser; Claude
can't do them.

Sherlock is Stanford's shared research cluster, run by SRCC. It is free to use for sponsored
accounts; PIs can buy nodes (the `<pi>` partition) and groups can buy Oak storage. Docs:
<https://www.sherlock.stanford.edu/docs/>. This profile was written from those pages. Items marked
**unconfirmed** were not on them; check them on the first login and correct this file.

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
without `BatchMode=yes` (it hangs on the password or Duo prompt).

**Failure messages**, read before doing anything, and don't retry in a loop:

- `Connection refused` after a few bad passwords: a temporary IP block. It clears in a few minutes;
  the Stanford VPN gives a different IP. Don't keep trying.
- `Permission denied` or a password prompt under `BatchMode`: the socket is gone. Ask the user to
  reconnect.
- `Access denied by pam_slurm_adopt: you have no active jobs on this node`: ssh to a compute node
  works only while you have a job there. Use `srun --jobid=<id> --overlap --pty bash` (user only).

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
```

`login.sherlock.stanford.edu` is a load-balanced alias. With a socket, every call lands on **one**
login node (the one the socket opened on), which is what you want here: `nohup` and `screen` started
there stay put. Still use Slurm for anything long-running. Don't pin a specific `lnNN` host.

SSH servers of your own on any Sherlock node (including localhost-only ones and ones inside
containers) are prohibited and can get the account suspended. Do not run `sshd`, VS Code server
tunnels or the like.

### Account

**(you)** A Sherlock account needs a Stanford SUNet ID and a sponsoring PI: the PI requests access
via the SRCC page, and the user then logs in. Asking for more quota or a partition is the user's job
(srcc-support@stanford.edu), not Claude's. Duo must be enrolled on the SUNet ID first.

## Storage

Use the env vars, not literal paths. `sh_quota` shows usage.

| Variable | Quota | Backed up | Use |
|---|---|---|---|
| `$HOME` | 15 GB | yes | dotfiles, small notes |
| `$GROUP_HOME` | 1 TB, **shared with the group** | yes | the project clone, `.venv`, the uv cache |
| `$SCRATCH` | 100 TB, 20 M inodes | **no, and purged** | job I/O, checkpoints, big outputs |
| `$GROUP_SCRATCH` | 100 TB, 20 M inodes | no, purged | the same, shared with the group |
| `$L_SCRATCH` | node-local SSD | deleted at job end | temporary files inside a job |
| `$OAK` | purchased | optional | long-term data, only if the group bought it |

- `$SCRATCH` is time-limited: files not touched for a while are deleted. The number of days is
  **unconfirmed**; read <https://www.sherlock.stanford.edu/docs/storage/filesystems/#expiration-policy>
  and write it here. So the clone lives in `$GROUP_HOME`, never in scratch, and anything that
  matters is copied off scratch (to git, or by `rsync`) when a run ends.
- Put job I/O on scratch, not `$HOME`. Sherlock is not a backup target.
- `du` skips dotfiles; use `sh_quota`, or `ncdu` from `ml system ncdu`.

Clone into the group home: `git clone github-<project>:<owner>/<repo>.git $GROUP_HOME/<project>`,
then `~/.local/bin/uv sync --frozen && mkdir -p slurm/logs`. Install uv pinned to the local version,
keeping it out of the shell rc files:

```bash
ssh -o BatchMode=yes sherlock 'curl -LsSf https://astral.sh/uv/<version>/install.sh | env UV_NO_MODIFY_PATH=1 sh'
```

**Keep uv's cache and Python installs next to the project**, or `$HOME` (15 GB) fills up. Export in
every login command and job script:

```bash
export UV_CACHE_DIR=$GROUP_HOME/.cache/uv
export UV_PYTHON_INSTALL_DIR=$GROUP_HOME/.local/share/uv/python
```

**Outbound internet and GitHub are unconfirmed.** The docs pages read don't say whether login or
compute nodes can reach github.com, PyPI or the uv installer. Test on the first login, on the login
node: `curl -sI https://github.com | head -1` and `ssh -T git@github.com`, and note the result here.
If compute nodes have no outbound access, `uv sync` and `git pull` stay on the login node (allowed:
they are installs and git), and jobs must not download anything.

Startup files: keep `~/.bashrc` light. Conda auto-activation or `PATH` entries that call out to
network storage can make a job's environment retrieval fail; Slurm then holds it as
`(user env retrieval failed requeued held)` and `scontrol release <jobid>` frees it. Check with
`time bash -i -c true`.

## Partitions and caps

Limits below are from the docs at the time of writing; `sh_part` prints the live ones, including
job-count limits.

| Partition | Max wall | Use |
|---|---|---|
| `dev` | 2 h | short tests, **including a small MIG GPU** — the short-test partition `SKILL.md` refers to. Per-user cap: the docs say 4 cores + 2 GPUs in one place and 2 cores + 8 GB in another (**unconfirmed**, read `sh_part`) |
| `normal` | 2 days (7 with `--qos=long`) | CPU work; default partition |
| `gpu` | 2 days | **GPU work.** 4 or 8 GPUs per node, **16 GPUs per user** |
| `bigmem` | 1 day | jobs over 256 GB |
| `owners` | 2 days | other owners' idle nodes, **preemptible**, includes GPUs |
| `<pi>` | 7 days | the PI's own partition, if they bought nodes; immediate start on those nodes |

- **Always pass `--time`.** The default is short (about 1–2 h), and an accurate limit lets backfill
  slot the job into a gap.
- **`gpu`-partition jobs without a GPU request are rejected** (`Job violates accounting/QOS policy`).
- Interactive shells: `sh_dev -c 4 -m 8GB -g 1 -p gpu`. That is for the user; Claude submits
  batch jobs.
- **Many small jobs:** the docs ask for job arrays or packing (`srun -n 1 ... &` then `wait`) rather
  than hundreds of separate submissions. `MaxSubmitJobsPerUser` means you hit the cap.

### GPUs

This is what the project is mostly for. A GPU job in `run_modes.sh` terms:

```bash
#SBATCH -p gpu
#SBATCH -G 1                  # --gpus; this site's docs use -G, not --gres
#SBATCH -c 8                  # CPUs per GPU: check what the code uses, GPUs idle if the host is starved
#SBATCH --mem=32GB
#SBATCH -t 04:00:00
```

- Related options: `--gpus-per-node`, `--gpus-per-task`, `--cpus-per-gpu`, `--mem-per-gpu`.
- **Pick the GPU with a constraint**, not by guessing: `-C GPU_SKU:<name>`, `-C GPU_MEM:<size>`,
  `-C GPU_GEN:<gen>`. The docs' example output lists only old cards (P40, P100); the cluster has
  newer ones. The live list is `node_feat -p gpu | grep GPU_` on the login node: **run it and record
  the SKUs here**. An impossible constraint is rejected at submit with
  `Requested node configuration is not available`.
- **Compute mode is exclusive by default.** `--gpu_cmode=shared` lets several processes share a card.
- **CUDA:** the pages read give no CUDA module name (**unconfirmed**; `ml spider cuda`). A Python
  environment whose wheels bundle their own CUDA libraries (for example `jax[cuda12]`, PyTorch) needs
  only the driver, and `nvidia-smi` on the node shows which. Test that first before loading a module.
  Print `nvidia-smi -L` and the library's device list on the first lines of every GPU job log, so a
  silent CPU fallback shows up at once.
- **Pilot on `dev` with `-G 1` first** (a small MIG slice, not a full card), then size the real job on
  `gpu`. Time per step on a MIG slice is not the time on a full GPU; size `--time` from a pilot on
  the partition the job will really use.
- **Preemptible runs on `owners`:** only for checkpointed jobs, with `--requeue`. Killed and
  requeued jobs restart from scratch, so write checkpoints to `$SCRATCH` and resume from them.
  `--qos=high_p` works only in the owner partitions, not in `gpu`.
- **Right-size the GPU count.** A card allocated and not driven is billed against fair share all the
  same. `seff <jobid>` doesn't show GPU use; run `nvidia-smi` in the job (a background sampler
  writing to the log every few minutes is enough) to see whether the GPU was busy.

**Fair share** (check live values; sites retune them): priority is job age, requested resources,
partition, and fair share, which is the one that differs between users. Fair share is lowered by
recent **CPU and GPU hours**, and decays over time (the half-life is **unconfirmed**; check with
`scontrol show config | grep ^Priority`). One GPU-hour is expensive, so the "screen, then expand"
rule in `SKILL.md` matters more here than on a CPU cluster.

## Site-specific breakage

- **No key login means no unattended reconnect.** A socket that dies overnight (or when the laptop
  sleeps and the network changes) stops every `ssh`, `rsync` and watcher until the user reopens it by
  hand. Tell the user before a long watch, and keep `ControlPersist` long. The jobs keep running.
  The 1Password auto-lock is not the cause here (there is no agent key), but **commit signing**
  still uses it, locally.
- **Don't multiplex two sockets to different login nodes**: processes started on one are invisible
  from the other.
- **Login-node limits are enforced, not advisory.** CPU time, memory and run time are capped and a
  process over the cap is killed. `git`, `uv sync`, `rsync` and `sbatch` are fine; an import check of
  a large JAX or PyTorch stack is better in a `dev` job.
- **Scratch purge:** see Storage. A resumed job that finds its checkpoint gone has hit the purge.
- **Different clusters, different speeds:** size `--time` from a pilot on this cluster, not from
  another one.
- Node features, partition limits and the CUDA story change as nodes are added; when `sh_part` or
  `node_feat` disagrees with this file, trust the cluster and fix the file.

## End of the project phase

Revoke the deploy key in the repo settings. Copy what you need off `$SCRATCH` (it is purged, not
yours to keep) and delete the rest. The clone and environment in `$GROUP_HOME` count against the
group's 1 TB, so remove them when the project ends.
