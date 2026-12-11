"""hybrid-compute/scripts: run_modes, push_results, watch_jobs, sync_data, and the Engaging helpers.

Every external command (ssh, rsync, timeout, sleep, osascript, uv) is a stub first on PATH that logs its argv.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "hybrid-compute"
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}
# ssh: -O check succeeds only once a login has "happened"; FAKE_SSH_FAIL makes logins fail;
# squeue counts come from the lines of $FAKE_COUNTS (popped one per call; a number, or "rc=N").
SSH = r"""#!/bin/bash
echo "ssh $*" >> "$STUB_LOG"
case "$*" in
  *"-O check"*) [ -e "$STUB_DIR/up" ]; exit $? ;;
  *squeue*)
    line=$(head -n 1 "$FAKE_COUNTS"); sed 1d "$FAKE_COUNTS" > "$FAKE_COUNTS.new"; mv "$FAKE_COUNTS.new" "$FAKE_COUNTS"
    case $line in rc=*) exit "${line#rc=}" ;; esac
    echo "$line"; [ "$line" != 0 ]; exit $? ;;
  *"cd "*) echo "== fit_a-1_0.out"; exit 0 ;;
esac
[ -z "${FAKE_SSH_FAIL-}" ] || exit 255
touch "$STUB_DIR/up"
"""
LOGGER = '#!/bin/bash\necho "$(basename "$0") $*" >> "$STUB_LOG"\n'
STUBS = {
    "ssh": SSH,
    "timeout": '#!/bin/bash\nshift\nexec "$@"\n',
    "sleep": "#!/bin/bash\nexit 0\n",
    "osascript": LOGGER,
}


class Sandbox(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name).resolve()
        self.home = self.dir / "home"
        (self.home / ".ssh").mkdir(parents=True)
        self.stubs = self.dir / "stubs"
        self.stubs.mkdir()
        self.log = self.dir / "stub.log"
        self.log.touch()
        for name, body in STUBS.items():
            self.stub(name, body)
        self.env = {
            **os.environ,
            **GIT_ENV,
            "HOME": str(self.home),
            "PATH": f"{self.stubs}{os.pathsep}{os.environ['PATH']}",
            "STUB_LOG": str(self.log),
            "STUB_DIR": str(self.dir),
            "FAKE_COUNTS": str(self.dir / "counts"),
        }
        self.env.pop("FAKE_SSH_FAIL", None)

    def tearDown(self):
        self._tmp.cleanup()

    def stub(self, name, body, where=None):
        p = (where or self.stubs) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
        p.chmod(0o755)

    def logged(self):
        return self.log.read_text().splitlines()

    def run_script(self, path, *args, **env):
        return subprocess.run(
            ["bash", str(path), *args],
            env={**self.env, **env},
            capture_output=True,
            text=True,
            cwd=self.dir,
            stdin=subprocess.DEVNULL,
        )

    def retargeted(self, script, pattern, line):
        """Copy a script with its placeholder path (the line matching `pattern`) replaced."""
        out = self.dir / "scripts" / script
        out.parent.mkdir(exist_ok=True)
        text = (SKILL / "scripts" / script).read_text()
        lines = [line if l.startswith(pattern) else l for l in text.splitlines()]
        out.write_text("\n".join(lines) + "\n")
        return out


class ClusterScriptsTest(Sandbox):
    """The three scripts that are shared by every cluster."""

    def test_run_modes_picks_the_mode_of_its_array_task(self):
        repo = self.dir / "clone"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, env=self.env, check=True)
        self.stub("uv", LOGGER, self.home / ".local" / "bin")
        script = self.retargeted("run_modes.sh", "REPO_DIR=", f"REPO_DIR={repo}")
        p = self.run_script(script, "fit.py", "modeA", "modeB", "modeC", SLURM_ARRAY_TASK_ID="1", SEED="3")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("task 1: fit.py modeB", p.stdout)
        self.assertIn("SEED=3", p.stdout.splitlines())
        self.assertIn("MODE=modeB", p.stdout.splitlines())
        self.assertEqual(self.logged(), ["uv run --frozen python fit.py modeB"])

    def test_run_modes_fails_when_the_clone_is_missing(self):
        script = self.retargeted("run_modes.sh", "REPO_DIR=", f"REPO_DIR={self.dir}/nope")
        p = self.run_script(script, "fit.py", "modeA", SLURM_ARRAY_TASK_ID="0")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.logged(), [])

    def test_run_modes_ships_no_real_cluster_path(self):
        """The #SBATCH values and REPO_DIR are placeholders the reader edits, not one site's values."""
        text = (SKILL / "scripts" / "run_modes.sh").read_text()
        self.assertIn("REPO_DIR=/path/to/cluster/clone/PROJECT", text)
        self.assertIn("#SBATCH -p PARTITION", text)

    def test_push_results_commits_only_result_files(self):
        git = lambda cwd, *a: subprocess.run(["git", "-c", "init.defaultBranch=main", *a], cwd=cwd, env=self.env, check=True, capture_output=True)
        origin, work = self.dir / "origin.git", self.dir / "clone"
        git(self.dir, "init", "-q", "--bare", str(origin))
        git(self.dir, "init", "-q", str(work))
        (work / "README").write_text("x\n")
        git(work, "add", "-A")
        git(work, "commit", "-q", "-m", "init")
        git(work, "remote", "add", "origin", str(origin))
        git(work, "push", "-q", "-u", "origin", "HEAD:main")
        (work / "01_exp").mkdir()
        (work / "01_exp" / "fig.png").write_text("png")
        (work / "01_exp" / "run.log").write_text("log")
        (work / "notes").mkdir()
        (work / "notes" / "fig.png").write_text("not an experiment folder")
        script = self.retargeted("push_results.sh", "cd ", f"cd {work}")
        p = self.run_script(script, "seeds 0-4")
        self.assertEqual(p.returncode, 0, p.stderr)
        shown = subprocess.run(["git", "--git-dir", str(origin), "show", "--name-only", "--format=%s", "main"], capture_output=True, text=True, env=self.env).stdout.split()
        self.assertIn("01_exp/fig.png", shown)
        self.assertNotIn("01_exp/run.log", shown)
        self.assertNotIn("notes/fig.png", shown)
        self.assertIn("results:", shown)
        again = self.run_script(script, "again")
        self.assertEqual((again.returncode, again.stdout.strip()), (0, "nothing to commit"))
        self.assertNotEqual(self.run_script(script).returncode, 0)  # message is required

    def test_watch_jobs_waits_for_the_queue_then_prints_logs(self):
        (self.dir / "counts").write_text("2\n1\n0\n")
        p = self.run_script(SKILL / "scripts" / "watch_jobs.sh", "^(fit_|lap_)", "cl", "~/proj", "0")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("== fit_a-1_0.out", p.stdout)
        calls = self.logged()
        self.assertEqual(len(calls), 4)  # three squeue polls, one log read
        self.assertTrue(all(c.startswith("ssh -o BatchMode=yes cl ") for c in calls))
        self.assertIn("squeue --me", calls[0])
        self.assertIn("cd ~/proj/slurm/logs", calls[3])

    def test_watch_jobs_stops_when_ssh_fails(self):
        (self.dir / "counts").write_text("rc=255\n")
        p = self.run_script(SKILL / "scripts" / "watch_jobs.sh", "fit_", "cl", "~/proj", "0")
        self.assertEqual(p.returncode, 1)
        self.assertIn("ssh failed (rc=255)", p.stdout)

    def test_watch_jobs_retries_when_squeue_fails(self):
        """A scheduler that is briefly unreachable must not read as an empty queue."""
        (self.dir / "counts").write_text("rc=3\n1\n0\n")
        p = self.run_script(SKILL / "scripts" / "watch_jobs.sh", "fit_", "cl", "~/proj", "0")
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertEqual(len(self.logged()), 4)  # failed poll, two polls, one log read

    def test_watch_jobs_stops_after_three_squeue_failures(self):
        (self.dir / "counts").write_text("rc=3\nrc=3\nrc=3\n0\n")
        p = self.run_script(SKILL / "scripts" / "watch_jobs.sh", "fit_", "cl", "~/proj", "0")
        self.assertEqual(p.returncode, 1)
        self.assertIn("squeue failed 3 times", p.stdout)

    def test_watch_jobs_requires_a_host_and_a_repo(self):
        """One shared copy has no sensible default for either, so both are required."""
        script = SKILL / "scripts" / "watch_jobs.sh"
        for args in (("fit_",), ("fit_", "cl")):
            p = self.run_script(script, *args)
            self.assertNotEqual(p.returncode, 0, args)
        self.assertEqual(self.logged(), [])  # nothing reached ssh

    def test_watch_jobs_refuses_values_that_could_break_out(self):
        script = SKILL / "scripts" / "watch_jobs.sh"
        for args in (("a'b", "cl", "~/p", "0"), ("fit", "cl; rm -rf x", "~/p", "0"), ("fit", "cl", "~/p; x", "0"), ("fit", "cl", "~/p", "1 2")):
            p = self.run_script(script, *args)
            self.assertEqual(p.returncode, 2, args)
        self.assertEqual(self.logged(), [])  # nothing reached ssh


class SyncDataTest(Sandbox):
    """sync_data.sh: rsync of one data folder, with the repo root and slurm/ off limits."""

    script = SKILL / "scripts" / "sync_data.sh"

    def setUp(self):
        super().setUp()
        self.stub("rsync", LOGGER)
        subprocess.run(["git", "init", "-q"], cwd=self.dir, env=self.env, check=True)
        (self.dir / "sub").mkdir()

    def test_pull_copies_the_cluster_folder_into_the_repo_root(self):
        p = subprocess.run(["bash", str(self.script), "pull", "cl", "~/proj", "03_runs/snaps/"], env=self.env, capture_output=True, text=True, cwd=self.dir / "sub")
        self.assertEqual(p.returncode, 0, p.stderr)
        (call,) = self.logged()
        self.assertIn("-e ssh -o BatchMode=yes", call)
        self.assertIn("--exclude slurm/", call)
        self.assertTrue(call.endswith(" cl:~/proj/03_runs/snaps/ ./03_runs/snaps/"), call)
        self.assertTrue((self.dir / "03_runs" / "snaps").is_dir())  # made at the root, not in sub/
        self.assertNotIn("--info", call)  # openrsync on macOS has no --info

    def test_push_makes_the_cluster_folder_first(self):
        (self.dir / "inputs").mkdir()
        p = self.run_script(self.script, "push", "cl", "~/proj", "inputs")
        self.assertEqual(p.returncode, 0, p.stderr)
        (call,) = self.logged()
        self.assertIn("--rsync-path mkdir -p ~/proj/inputs && rsync", call)
        self.assertTrue(call.endswith(" ./inputs/ cl:~/proj/inputs/"), call)
        self.assertNotEqual(self.run_script(self.script, "push", "cl", "~/proj", "missing").returncode, 0)

    def test_delete_is_a_dry_run_until_confirmed(self):
        p = self.run_script(self.script, "pull", "cl", "~/proj", "data", "--delete")
        self.assertEqual(p.returncode, 3)
        (dry,) = self.logged()
        self.assertIn("--delete", dry)
        self.assertIn("--dry-run", dry)
        p = self.run_script(self.script, "pull", "cl", "~/proj", "data", "--delete", CONFIRM_DELETE="1")
        self.assertEqual(p.returncode, 0, p.stderr)
        real = self.logged()[1]
        self.assertIn("--delete", real)
        self.assertNotIn("--dry-run", real)

    def test_refuses_the_root_slurm_and_values_that_could_break_out(self):
        bad = [
            ("pull", "cl", "~/p", "."), ("pull", "cl", "~/p", "/"), ("pull", "cl", "~/p", "a/../.."),
            ("pull", "cl", "~/p", "/abs"), ("pull", "cl", "~/p", "~/x"), ("pull", "cl", "~/p", "slurm/logs"),
            ("pull", "cl", "~/p", "a b"), ("pull", "cl; x", "~/p", "d"), ("pull", "cl", "~/p;x", "d"),
            ("sync", "cl", "~/p", "d"), ("pull", "cl", "~/p", "d", "--force"),
        ]
        for args in bad:
            self.assertEqual(self.run_script(self.script, *args).returncode, 2, args)
        self.assertEqual(self.logged(), [])  # nothing reached rsync


class EngagingConnectTest(Sandbox):
    script = SKILL / "scripts" / "engaging" / "engaging-connect"

    def test_noop_when_connection_is_up(self):
        (self.dir / "up").touch()
        p = self.run_script(self.script)
        self.assertEqual((p.returncode, p.stdout.strip()), (0, "connection already up"))
        self.assertEqual(self.logged(), ["ssh -O check orcd-login"])

    def test_one_attempt_then_cooldown_after_failure(self):
        p = self.run_script(self.script, FAKE_SSH_FAIL="1")
        self.assertEqual(p.returncode, 1)
        self.assertTrue((self.home / ".ssh" / "engaging-connect.lastfail").exists())
        p = self.run_script(self.script, FAKE_SSH_FAIL="1")
        self.assertEqual(p.returncode, 2)  # refused within 10 minutes
        self.assertEqual(len([c for c in self.logged() if "-fN" in c]), 1)  # no second login
        p = self.run_script(self.script, "--force")  # --force tries again, and succeeds
        self.assertEqual((p.returncode, p.stdout.splitlines()[-1]), (0, "connected"))
        self.assertFalse((self.home / ".ssh" / "engaging-connect.lastfail").exists())

    def test_login_uses_the_duo_askpass_helper(self):
        self.stub("ssh", SSH.replace('echo "ssh $*"', 'echo "ssh askpass=$SSH_ASKPASS require=$SSH_ASKPASS_REQUIRE $*"'))
        self.run_script(self.script)
        login = [c for c in self.logged() if "-fN" in c]
        self.assertEqual(len(login), 1)
        self.assertIn(f"askpass={self.home}/.local/bin/duo-askpass require=force", login[0])


class DuoAskpassTest(Sandbox):
    script = SKILL / "scripts" / "engaging" / "duo-askpass"

    def test_answers_only_the_duo_menu(self):
        for prompt in ("Passcode or option (1-3): ", "Duo two-factor login for <kerb>"):
            p = self.run_script(self.script, prompt)
            self.assertEqual((p.returncode, p.stdout.strip()), (0, "push"), prompt)
        for prompt in ("<kerb>@host's password: ", "Enter passphrase for key '/x/id': ", "Are you sure you want to continue connecting (yes/no)? "):
            p = self.run_script(self.script, prompt)
            self.assertEqual((p.returncode, p.stdout), (1, ""), prompt)
        self.assertEqual(len((self.home / ".ssh" / "engaging-connect.log").read_text().splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
