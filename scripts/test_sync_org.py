#!/usr/bin/env python3
"""Tests for scripts/sync_org.py: `org.assign_only` validation and rendering.

Run from the repo root (needs PyYAML, like sync_org.py itself):

    uv run --with pyyaml python -m unittest scripts/test_sync_org.py

Each test builds a small synthetic org in a temporary directory; the real
profiles/ tree is never read or written.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import yaml  # noqa: F401
except ImportError:  # pragma: no cover - sync_org.py needs PyYAML too
    yaml = None

sys.path.insert(0, str(Path(__file__).resolve().parent))

if yaml is not None:
    import sync_org  # noqa: E402

# name -> org block (YAML text, indented under `org:`)
BASE_ORG = {
    "ceo": "  division: Executive\n  reports_to: principal\n",
    "chro": ("  division: Executive\n  reports_to: ceo\n{assign_only}"
             "  works_with:\n    - cfo\n"),
    "cfo": "  division: Executive\n  reports_to: ceo\n",
    "talent-scout": "  division: Executive\n  reports_to: chro\n",
}


@unittest.skipIf(yaml is None, "PyYAML not installed")
class AssignOnlyTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sync-org-test-"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def build(self, assign_only_line: str, scout_reports_to: str = "chro") -> "sync_org.Org":
        for name, block in BASE_ORG.items():
            block = block.replace("{assign_only}", assign_only_line)
            if name == "talent-scout":
                block = block.replace("reports_to: chro", "reports_to: " + scout_reports_to)
            d = self.root / "profiles" / name
            d.mkdir(parents=True)
            (d / "profile.yaml").write_text(f"name: {name}\ndescription: {name} profile\norg:\n{block}")
        return sync_org.Org(self.root)

    def test_reports_is_valid(self):
        org = self.build("  assign_only: reports\n")
        self.assertEqual(org.errors, [])
        self.assertEqual(org.may_assign("chro"), ["talent-scout"])

    def test_wrong_string_values_rejected(self):
        for value in ("peers", "true", "'reports '"):
            with self.subTest(value=value):
                shutil.rmtree(self.root / "profiles", ignore_errors=True)
                org = self.build(f"  assign_only: {value}\n")
                self.assertIn("profiles/chro/profile.yaml: org.assign_only: must be `reports`", org.errors)

    def test_non_string_values_rejected_without_crash(self):
        # CTO delta review S1 / security re-review N6: a list or mapping raised TypeError.
        for value in ("[reports]", "{a: b}", "1", "null"):
            with self.subTest(value=value):
                shutil.rmtree(self.root / "profiles", ignore_errors=True)
                org = self.build(f"  assign_only: {value}\n")
                self.assertIn("profiles/chro/profile.yaml: org.assign_only: must be `reports`", org.errors)

    def test_needs_a_report(self):
        org = self.build("  assign_only: reports\n", scout_reports_to="ceo")
        self.assertIn("profiles/chro/profile.yaml: org.assign_only: needs at least one profile that reports to it",
                      org.errors)

    def test_agents_intro_for_assign_only(self):
        # CTO delta review S2: no "hand work to" for a profile that may assign only to its reports.
        org = self.build("  assign_only: reports\n")
        text = org.position("chro")
        self.assertIn(sync_org.POSITION_INTRO_ASSIGN_ONLY, text)
        self.assertNotIn("hand work to", text)
        self.assertIn("assign cards only to your direct reports", text)
        self.assertIn("- **Works with:**", text)

    def test_agents_intro_unchanged_without_assign_only(self):
        org = self.build("")
        self.assertEqual(org.errors, [])
        for name in ("chro", "cfo", "talent-scout"):
            text = org.position(name)
            self.assertIn(sync_org.POSITION_INTRO, text)
            self.assertNotIn(sync_org.POSITION_INTRO_ASSIGN_ONLY, text)


if __name__ == "__main__":
    unittest.main()
