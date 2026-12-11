#!/bin/bash
# Run LOCALLY (e.g. as a background task): wait until no job whose name matches REGEX is queued,
# then print the last lines of their logs. Matches by name, because `squeue -j a,b,c` prints
# nothing if any ID is invalid, which looks like "done". Stops loudly if ssh fails, or if squeue fails three
# checks in a row (one failure is retried: the scheduler can be briefly unreachable).
#   scripts/watch_jobs.sh '^(fit_|lap_)' <alias> <cluster-repo> 600
set -u
REGEX=${1:?name regex}; HOST=${2:?ssh alias for the cluster}
REPO=${3:?cluster repo path, e.g. /path/to/cluster/clone/PROJECT}; EVERY=${4:-600}
# These values are pasted into commands run on the cluster: refuse anything that could break out.
case $REGEX in *\'*) echo "regex must not contain a single quote"; exit 2 ;; esac
safe_host='^[A-Za-z0-9][A-Za-z0-9._-]*$'; safe_path='^[~A-Za-z0-9_./-]+$'
[[ $HOST =~ $safe_host && $REPO =~ $safe_path && $EVERY =~ ^[0-9]+$ ]] || { echo "bad host, repo path or interval"; exit 2; }
fails=0
while :; do
  # squeue's own failure (e.g. "Unable to contact slurm controller", ssh fine) exits 3, so it never reads as "0 jobs"
  n=$(ssh -o BatchMode=yes "$HOST" "out=\$(squeue --me -h -o %j) || exit 3; printf '%s\n' \"\$out\" | grep -cE '$REGEX'" 2>/dev/null); rc=$?
  if [ $rc -eq 3 ]; then  # the scheduler is briefly unreachable: try again, stop after three misses in a row
    fails=$((fails + 1)); [ $fails -ge 3 ] && { echo "squeue failed $fails times in a row; stopping watcher"; exit 1; }
    sleep "$EVERY"; continue
  fi
  fails=0
  [ $rc -gt 1 ] && { echo "ssh failed (rc=$rc); stopping watcher"; exit 1; }   # grep -c exits 1 on 0 matches
  [ "$n" = "0" ] && break
  sleep "$EVERY"
done
ssh -o BatchMode=yes "$HOST" "cd $REPO/slurm/logs && for f in \$(ls -t | head -40); do \
  j=\${f%%-*}; echo \"\$j\" | grep -qE '$REGEX' && { echo \"== \$f\"; tail -n 3 \"\$f\"; }; done"
