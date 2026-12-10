"""bump_refs.py: propose newer release tags for tag-pinned registry entries."""

import contextlib
import io
import json
import unittest
from unittest import mock

from helpers import TempRepo

import bump_refs
import skillreg


def run(root, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = bump_refs.main(list(args), root=root)
    return code, out.getvalue()


TAGS = {"o/fig": {"v0.1.0", "v0.2.0", "v0.10.0"}, "o/cur": {"v1.0.0"}, "o/mono": {"alpha/v2026.11.01", "beta/v2026.11.05"}}
LATEST = {"o/fig": "v0.10.0", "o/cur": "v1.0.0", "o/main": "v9.9.9", ("o/mono", "alpha/"): "alpha/v2026.12.10"}


class BumpRefsTest(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.repo.external("fig", repo="o/fig", ref="v0.2.0")
        self.repo.external("cur", repo="o/cur", ref="v1.0.0")
        self.repo.external("tracker", repo="o/main", ref="main")
        self.repo.external("alpha", entry={"name": "alpha", "description": "d", "source": {
            "repo": "o/mono", "path": "packages/alpha/skills/alpha", "ref": "alpha/v2026.11.01", "tagPrefix": "alpha/"}})
        self.patches = [
            mock.patch.object(bump_refs, "is_tag", side_effect=lambda repo, ref: ref in TAGS.get(repo, set())),
            mock.patch.object(bump_refs, "latest_release", side_effect=lambda repo, prefix=None: LATEST[(repo, prefix)] if (repo, prefix) in LATEST else LATEST[repo]),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.repo.close()

    def ref(self, name):
        return json.loads((self.repo.root / "registry" / f"{name}.json").read_text(encoding="utf-8"))["source"]["ref"]

    def test_bumps_only_tag_pinned_entries_that_are_behind(self):
        code, msg = run(self.repo.root)
        self.assertEqual(code, 0)
        self.assertEqual(sorted(msg.strip().splitlines()),
                         ["alpha: alpha/v2026.11.01 -> alpha/v2026.12.10", "fig: v0.2.0 -> v0.10.0"])
        self.assertEqual((self.ref("fig"), self.ref("cur"), self.ref("tracker")), ("v0.10.0", "v1.0.0", "main"))
        self.assertEqual(self.ref("alpha"), "alpha/v2026.12.10")  # the entry keeps its tagPrefix
        self.assertIn('"tagPrefix": "alpha/"', (self.repo.root / "registry" / "alpha.json").read_text(encoding="utf-8"))
        text = (self.repo.root / "registry" / "fig.json").read_text(encoding="utf-8")
        self.assertTrue(text.endswith("}\n") and '\n  "source"' in text)  # same formatting as before

    def test_dry_run_writes_nothing(self):
        code, msg = run(self.repo.root, "--dry-run")
        self.assertEqual((code, sorted(msg.strip().splitlines())),
                         (0, ["alpha: alpha/v2026.11.01 -> alpha/v2026.12.10", "fig: v0.2.0 -> v0.10.0"]))
        self.assertEqual(self.ref("fig"), "v0.2.0")

    def test_current_prints_nothing(self):
        run(self.repo.root)
        self.assertEqual(run(self.repo.root), (0, ""))

    def test_never_moves_backwards(self):
        LATEST["o/fig"] = "v0.1.0"
        LATEST[("o/mono", "alpha/")] = "alpha/v2026.10.28"
        try:
            self.assertEqual(run(self.repo.root), (0, ""))
        finally:
            LATEST["o/fig"] = "v0.10.0"
            LATEST[("o/mono", "alpha/")] = "alpha/v2026.12.10"

    def test_api_error_is_reported_and_others_continue(self):
        def boom(repo, prefix=None):
            if repo == "o/cur":
                raise skillreg.SkillError("cur: cannot read the latest release of o/cur")
            return LATEST[(repo, prefix)] if (repo, prefix) in LATEST else LATEST[repo]
        with mock.patch.object(bump_refs, "latest_release", side_effect=boom):
            code, msg = run(self.repo.root)
        self.assertEqual(code, 1)
        self.assertIn("cur: cannot read", msg)
        self.assertIn("fig: v0.2.0 -> v0.10.0", msg)
        self.assertEqual(self.ref("fig"), "v0.10.0")


class LatestReleaseTest(unittest.TestCase):
    """latest_release: the repository's latest release, or with a prefix the newest release of that package."""

    RELEASES = [
        {"tag_name": "beta/v2026.12.12", "prerelease": False, "draft": False},   # another package, newest of all
        {"tag_name": "alpha/v2026.12.20", "prerelease": True, "draft": False},   # a pre-release: skipped
        {"tag_name": "alpha/v2026.12.10", "prerelease": False, "draft": False},
        {"tag_name": "alpha/v2026.12.10.2", "prerelease": False, "draft": True},  # a draft: skipped
        {"tag_name": "alpha/v2026.11.01", "prerelease": False, "draft": False},
        {"tag_name": "v0.2.0", "prerelease": False, "draft": False},
    ]

    def test_without_a_prefix_it_is_the_latest_release(self):
        with mock.patch.object(skillreg, "github", return_value=json.dumps({"tag_name": "v1.2.3"}).encode()) as g:
            self.assertEqual(bump_refs.latest_release("o/r"), "v1.2.3")
        g.assert_called_once_with("repos/o/r/releases/latest")

    def test_with_a_prefix_it_is_that_packages_newest_published_release(self):
        with mock.patch.object(skillreg, "github", return_value=json.dumps(self.RELEASES).encode()) as g:
            self.assertEqual(bump_refs.latest_release("o/r", "alpha/"), "alpha/v2026.12.10")
        g.assert_called_once_with("repos/o/r/releases?per_page=100")

    def test_a_prefix_with_no_release_is_an_error(self):
        with mock.patch.object(skillreg, "github", return_value=json.dumps(self.RELEASES).encode()):
            with self.assertRaises(skillreg.SkillError):
                bump_refs.latest_release("o/r", "gamma/")


if __name__ == "__main__":
    unittest.main()
