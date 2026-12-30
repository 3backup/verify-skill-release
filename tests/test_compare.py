"""Run only against fictional, local fixtures."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/verify-skill-release/scripts/compare.py"


class CompareTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = [Path(tmp.name).resolve() / name for name in ("source", "installed")]
        for root in (self.a, self.b):
            root.mkdir()
            (root / "SKILL.md").write_text("# Review invoice totals\n")
            (root / "example.csv").write_text("amount\n42\n")

    def check(self, code):
        result = subprocess.run([sys.executable, "-B", SCRIPT, self.a, self.b],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_same_directory(self):
        self.b = self.a
        self.check(2)

    def test_exact(self):
        self.assertEqual(self.check(0)["expected_files"], 2)

    def test_differences(self):
        (self.b / "SKILL.md").write_text("# Check invoice amounts\n")
        (self.b / "example.csv").unlink()
        (self.b / ".extra").write_text("unexpected")
        self.assertEqual(self.check(1), {"expected_files": 2, "changed": ["SKILL.md"],
                                        "missing": ["example.csv"], "extra": [".extra"]})

    def test_symlink(self):
        (self.b / "loop").symlink_to(self.b)
        self.check(2)

    def test_shared_file_under_another_name(self):
        os.link(self.a / "example.csv", self.b / "copy.csv")
        self.check(2)

    def test_shared_skill_file(self):
        (self.b / "SKILL.md").unlink()
        os.link(self.a / "SKILL.md", self.b / "SKILL.md")
        self.check(2)

    def test_missing_reference(self):
        (self.a / "SKILL.md").unlink()
        self.check(2)

    def test_missing_installed_entry(self):
        (self.b / "SKILL.md").unlink()
        self.assertEqual(self.check(1)["missing"], ["SKILL.md"])
