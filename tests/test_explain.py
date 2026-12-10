#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""onekvm-ext explain: the level at which coding agents explain things, kept for later sessions."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / "tools/onekvm-ext"


class ExplainTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="onekvm-ext-explain-")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "home"
        self.env = {**os.environ, "ONEKVM_EXT_HOME": str(self.home)}

    def explain(self, *arguments):
        return subprocess.run([TOOL, "explain", *arguments], env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60, check=False)

    def test_asks_until_the_user_chooses(self):
        result = self.explain()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("has not chosen how to explain things yet", result.stdout)
        for line in ("simple: Simply, without technical words", "medium: With some technical words",
                     "technical: Technically, as to a developer"):
            self.assertIn(line, result.stdout)
        self.assertFalse(self.home.exists())

    def test_the_choice_is_kept(self):
        self.assertEqual(self.explain("technical").returncode, 0)
        self.assertEqual((self.home / "explain").read_text(), "technical\n")
        result = self.explain()
        self.assertIn("Explanation level: technical", result.stdout)
        self.assertIn("The user is a developer", result.stdout)
        self.assertIn("keep commands, file names and menu paths exact", result.stdout)
        self.assertIn("ELI5", self.explain("simple").stdout)

    def test_unknown_levels_are_refused(self):
        self.assertEqual(self.explain("expert").returncode, 2)
        (self.home).mkdir(parents=True)
        (self.home / "explain").write_text("expert\n")
        self.assertIn("has not chosen", self.explain().stdout)


if __name__ == "__main__":
    unittest.main()
