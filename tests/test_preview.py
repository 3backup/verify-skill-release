"""Offline behavior checks for rendered skill previews."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "skills/verify-skill-release"
SCRIPT = ROOT / "scripts/preview.py"
EXAMPLES = ROOT / "examples"
CMD = "npx skills add example/invoice-kit --skill review-invoice"
CURRENT = (EXAMPLES / "release.html").read_text()


class PreviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        self.snapshot = home / "snapshot.html"
        self.snapshot.write_text(CURRENT)
        self.command = home / "command.txt"
        self.command.write_text(CMD)
        self.reference = EXAMPLES / "release.html"

    def check(self, code, expanded=True, prior=True):
        args = [sys.executable, "-B", SCRIPT, self.reference, self.snapshot,
                "--command-file", self.command, "--repo", "example/invoice-kit",
                "--skill", "review-invoice"]
        if expanded:
            args.append("--expanded")
        if prior:
            args.extend(["--previous", EXAMPLES / "prior.html"])
        p = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(p.returncode, code, p.stderr)
        return json.loads(p.stdout)

    def test_exact_or_formatted(self):
        self.command.write_text("$ " + CMD.replace("example/", "https://github.com/example/"))
        self.snapshot.write_text(CURRENT.replace("line items", "<b>line</b>   items"))
        self.assertEqual(self.check(0, prior=False)["preview"], "current")

    def test_example_stale_body_matching_headings(self):
        self.snapshot = EXAMPLES / "listing.html"
        self.command = EXAMPLES / "command.txt"
        self.assertEqual(self.check(1), {"command": "match", "headings": "match",
                                         "body": "mismatch", "preview": "matches_previous"})

    def test_different_without_prior(self):
        self.snapshot = EXAMPLES / "listing.html"
        self.assertEqual(self.check(1, prior=False)["preview"], "different")

    def test_wrong_command_even_when_current(self):
        for command in [CMD + "-plus", CMD.replace("example/", "other/"), CMD + " && echo ignored"]:
            with self.subTest(command=command):
                self.command.write_text(command)
                result = self.check(1)
                self.assertEqual((result["preview"], result["command"]), ("current", "mismatch"))

    def test_missing_expansion(self):
        self.assertEqual(self.check(2, expanded=False)["preview"], "unverified")

    def test_collapsed_elements_are_incomplete(self):
        for tag in ("dialog", "details"):
            with self.subTest(tag=tag):
                self.snapshot.write_text(f"<{tag}>{CURRENT}</{tag}>")
                self.assertEqual(self.check(2)["preview"], "unverified")

    def test_expanded_details_preserve_word_boundaries(self):
        self.snapshot.write_text(CURRENT.replace("Round only the final total.",
            "<details open><summary>Round</summary>only the final total.</details>"))
        self.assertEqual(self.check(0)["preview"], "current")

    def test_split_prompt_is_incomplete(self):
        self.command.write_text("$ \n" + CMD)
        self.assertEqual(self.check(2)["preview"], "unverified")

    def test_heading_level_matters(self):
        self.snapshot.write_text(CURRENT.replace("h2>", "h3>"))
        self.assertEqual(self.check(1)["headings"], "mismatch")

    def test_paragraph_moved_to_another_section(self):
        self.snapshot.write_text(CURRENT.replace("<h2>Rounding</h2>", "") + "<h2>Rounding</h2>")
        self.assertEqual(self.check(1)["body"], "mismatch")

    def test_missing_and_invalid_fragments(self):
        for data in ["", "<h1>A</h1>", "<p>A</p>", CURRENT + "<script>x</script>",
                     CURRENT + "<p hidden>Old</p>", CURRENT + "<h2>Unclosed"]:
            with self.subTest(data=data):
                self.snapshot.write_text(data)
                self.assertEqual(self.check(2)["preview"], "unverified")
        self.snapshot.unlink()
        self.assertEqual(self.check(2)["preview"], "unverified")

    def test_repeat_input_and_symlink(self):
        self.snapshot.unlink()
        self.snapshot.symlink_to(self.reference)
        self.check(2)
        self.snapshot = self.reference
        self.check(2)

    def test_limits_and_privacy(self):
        self.snapshot.write_text("x" * 2_000_001)
        self.check(2)
        self.snapshot.write_text(CURRENT + "<p>Example confidential text</p>")
        self.assertNotIn("confidential", str(self.check(1)))
