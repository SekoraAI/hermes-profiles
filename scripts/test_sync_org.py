#!/usr/bin/env python3
"""Tests for scripts/sync_org.py: `org.assign_only` validation and rendering, and
missing input files (AGENTS.md, SOUL.md, ORG-CHART.md).

Run from the repo root (needs PyYAML, like sync_org.py itself):

    uv run --with pyyaml python -m unittest scripts/test_sync_org.py

Each test builds a small synthetic org in a temporary directory; the real
profiles/ tree is never read or written.
"""
from __future__ import annotations

import shutil
import subprocess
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


SCRIPTS = Path(__file__).resolve().parent
CHART = "# Org chart\n\n" + "".join(
    f"<!-- BEGIN GENERATED: {name} -->\n<!-- END GENERATED: {name} -->\n\n"
    for name in ("overview", "full", "divisions", "roster"))
MISSING = "missing; its Org Position cannot be generated or checked"


@unittest.skipIf(yaml is None, "PyYAML not installed")
class MissingInputTest(unittest.TestCase):
    """A missing AGENTS.md, SOUL.md or ORG-CHART.md is one error, not a traceback."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sync-org-missing-test-"))
        for name, block in BASE_ORG.items():
            d = self.root / "profiles" / name
            d.mkdir(parents=True)
            (d / "profile.yaml").write_text(
                f"name: {name}\ndescription: {name} profile\norg:\n{block.replace('{assign_only}', '')}")
            (d / "AGENTS.md").write_text(f"# {name}\n\nAgent rules.\n")
            (d / "SOUL.md").write_text(f"# {name}\n\nSoul.\n")
        (self.root / "ORG-CHART.md").write_text(CHART)
        (self.root / "scripts").mkdir()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def stale(self, rel: str) -> str:
        return f"{rel}: out of date; run `uv run --with pyyaml python scripts/sync_org.py`"

    def snapshot(self) -> dict[str, bytes]:
        return {str(p.relative_to(self.root)): p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPTS / "sync_org.py"), *args, str(self.root)],
                              capture_output=True, text=True, check=False)

    def test_complete_tree_reports_only_stale_files(self):
        self.assertEqual(sync_org.check(self.root), [self.stale(rel) for rel in (
            "profiles/ceo/AGENTS.md", "profiles/ceo/SOUL.md", "profiles/cfo/AGENTS.md", "profiles/cfo/SOUL.md",
            "profiles/chro/AGENTS.md", "profiles/chro/SOUL.md", "profiles/talent-scout/AGENTS.md",
            "profiles/talent-scout/SOUL.md", "ORG-CHART.md", "ORG-CHART.yaml", "scripts/org-managers.txt")])

    def test_missing_agents_md_is_one_error_and_other_files_are_checked(self):
        (self.root / "profiles/cfo/AGENTS.md").unlink()
        self.assertEqual(sync_org.check(self.root), [f"profiles/cfo/AGENTS.md: {MISSING}"] + [
            self.stale(rel) for rel in (
                "profiles/ceo/AGENTS.md", "profiles/ceo/SOUL.md", "profiles/cfo/SOUL.md",
                "profiles/chro/AGENTS.md", "profiles/chro/SOUL.md", "profiles/talent-scout/AGENTS.md",
                "profiles/talent-scout/SOUL.md", "ORG-CHART.md", "ORG-CHART.yaml", "scripts/org-managers.txt")])

    def test_missing_soul_md_is_one_error_and_other_files_are_checked(self):
        (self.root / "profiles/chro/SOUL.md").unlink()
        self.assertEqual(sync_org.check(self.root), [f"profiles/chro/SOUL.md: {MISSING}"] + [
            self.stale(rel) for rel in (
                "profiles/ceo/AGENTS.md", "profiles/ceo/SOUL.md", "profiles/cfo/AGENTS.md", "profiles/cfo/SOUL.md",
                "profiles/chro/AGENTS.md", "profiles/talent-scout/AGENTS.md",
                "profiles/talent-scout/SOUL.md", "ORG-CHART.md", "ORG-CHART.yaml", "scripts/org-managers.txt")])

    def test_missing_org_chart_md_is_one_error_and_other_files_are_checked(self):
        (self.root / "ORG-CHART.md").unlink()
        self.assertEqual(sync_org.check(self.root), [
            "ORG-CHART.md: missing; its generated regions and ORG-CHART.yaml cannot be generated or checked"] + [
            self.stale(rel) for rel in (
                "profiles/ceo/AGENTS.md", "profiles/ceo/SOUL.md", "profiles/cfo/AGENTS.md", "profiles/cfo/SOUL.md",
                "profiles/chro/AGENTS.md", "profiles/chro/SOUL.md", "profiles/talent-scout/AGENTS.md",
                "profiles/talent-scout/SOUL.md", "scripts/org-managers.txt")])

    def test_one_line_per_missing_file(self):
        (self.root / "profiles/cfo/AGENTS.md").unlink()
        (self.root / "profiles/cfo/SOUL.md").unlink()
        problems = sync_org.check(self.root)
        self.assertEqual(problems[:2], [f"profiles/cfo/AGENTS.md: {MISSING}", f"profiles/cfo/SOUL.md: {MISSING}"])
        self.assertFalse(any(p.startswith("profiles/cfo/") for p in problems[2:]))

    def test_report_missing_profile_files_false_leaves_profile_files_to_the_validator(self):
        (self.root / "profiles/cfo/AGENTS.md").unlink()
        (self.root / "profiles/chro/SOUL.md").unlink()
        problems = sync_org.check(self.root, report_missing_profile_files=False)
        self.assertFalse(any("cfo/AGENTS.md" in p or "chro/SOUL.md" in p for p in problems))
        self.assertIn(self.stale("ORG-CHART.md"), problems)
        # The validator has no check of its own for ORG-CHART.md, so that line stays.
        (self.root / "ORG-CHART.md").unlink()
        self.assertIn("ORG-CHART.md: missing; its generated regions and ORG-CHART.yaml cannot be generated or checked",
                      sync_org.check(self.root, report_missing_profile_files=False))

    def test_cli_check_exits_1_and_prints_the_error_without_traceback(self):
        (self.root / "profiles/cfo/AGENTS.md").unlink()
        result = self.run_cli("--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"- profiles/cfo/AGENTS.md: {MISSING}\n", result.stderr)
        self.assertIn(f"- {self.stale('ORG-CHART.md')}\n", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_write_mode_exits_1_and_writes_nothing(self):
        for missing in ("profiles/cfo/AGENTS.md", "profiles/chro/SOUL.md", "ORG-CHART.md"):
            with self.subTest(missing=missing):
                (self.root / missing).unlink()
                before = self.snapshot()
                result = self.run_cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"- {missing}: missing;", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn("updated ", result.stdout)
                self.assertEqual(self.snapshot(), before)
                (self.root / missing).write_text(CHART if missing == "ORG-CHART.md" else "# restored\n")

    def test_write_mode_still_writes_a_complete_tree(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sync_org.check(self.root), [])


if __name__ == "__main__":
    unittest.main()
