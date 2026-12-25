import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from treedeltabrief import analyze, export_git_tree


@unittest.skipUnless(shutil.which("git"), "git not installed")
class ActualTreeTest(unittest.TestCase):
    def test_real_git_state(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)

            def git(*args):
                return subprocess.run(
                    ["git", "-C", d, *args], capture_output=True, text=True, check=True
                ).stdout.strip()

            git("init")
            (p / "sample.txt").write_text("first", encoding="utf8")
            git("add", "sample.txt")
            a = git("write-tree")
            (p / "sample.txt").write_text("second", encoding="utf8")
            git("add", "sample.txt")
            b = git("write-tree")
            r = analyze(
                {
                    "before": export_git_tree(p, a),
                    "after": export_git_tree(p, b),
                    "links": [],
                    "max_bytes": 100,
                },
                p,
            )
            self.assertEqual(r["details"]["changed"], ["sample.txt"])
