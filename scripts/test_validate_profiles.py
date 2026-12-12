#!/usr/bin/env python3
"""Tests for scripts/validate_profiles.py: the unfinished-draft check, and a missing
AGENTS.md or SOUL.md reported once while every other check still runs.

Run from the repo root (needs PyYAML, like validate_profiles.py itself):

    uv run --with pyyaml python -m unittest scripts/test_validate_profiles.py

Each test builds a small synthetic profiles/ tree in a temporary directory; the
real profiles/ tree is never read or written.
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
except ImportError:  # pragma: no cover - validate_profiles.py needs PyYAML too
    yaml = None

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

if yaml is not None:
    import validate_profiles  # noqa: E402

DRAFT_MESSAGE = "draft file; install it over the real file (SOUL.md/AGENTS.md) and delete the draft before merge"
TODO_MESSAGE = "TODO placeholder line"
CLEAN = "# Title\n\nFinished content.\n"


@unittest.skipIf(yaml is None, "PyYAML not installed")
class UnfinishedDraftsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="validate-profiles-test-"))
        for name in ("alpha", "beta"):
            self.write(f"profiles/{name}/SOUL.md", CLEAN)
            self.write(f"profiles/{name}/AGENTS.md", CLEAN)
            self.write(f"profiles/{name}/README.md", CLEAN)
            self.write(f"profiles/{name}/skills/some-skill/SKILL.md", "---\nname: some-skill\n---\n\nBody.\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def errors(self) -> list[str]:
        return validate_profiles.check_unfinished_drafts(self.root)

    def test_clean_tree_passes(self):
        self.assertEqual(self.errors(), [])

    def test_soul_and_agents_drafts_fail(self):
        self.write("profiles/alpha/SOUL.draft.md", CLEAN)
        self.write("profiles/alpha/AGENTS.draft.md", CLEAN)
        self.assertEqual(self.errors(), [
            f"profiles/alpha/AGENTS.draft.md: {DRAFT_MESSAGE}",
            f"profiles/alpha/SOUL.draft.md: {DRAFT_MESSAGE}",
        ])

    def test_upper_case_draft_fails(self):
        self.write("profiles/alpha/SOUL.DRAFT.md", CLEAN)
        self.assertEqual(self.errors(), [f"profiles/alpha/SOUL.DRAFT.md: {DRAFT_MESSAGE}"])

    def test_draft_under_skills_fails(self):
        self.write("profiles/beta/skills/some-skill/notes.draft.md", CLEAN)
        self.assertEqual(self.errors(), [f"profiles/beta/skills/some-skill/notes.draft.md: {DRAFT_MESSAGE}"])

    def test_todo_in_soul_fails(self):
        self.write("profiles/alpha/SOUL.md", "# Title\n\nTODO: write the soul\n")
        self.assertEqual(self.errors(), [
            f"profiles/alpha/SOUL.md:3: {TODO_MESSAGE} (1 in file); write the content before merge",
        ])

    def test_todo_in_agents_fails(self):
        self.write("profiles/beta/AGENTS.md", "TODO: triggers\n\nText.\n")
        self.assertEqual(self.errors(), [
            f"profiles/beta/AGENTS.md:1: {TODO_MESSAGE} (1 in file); write the content before merge",
        ])

    def test_indented_list_and_quote_forms_fail(self):
        for line in ("   TODO: indented", "- TODO: list item", "* TODO: star item",
                     "> TODO: quote", "  > - TODO: nested", "\tTODO: tab"):
            with self.subTest(line=line):
                self.write("profiles/alpha/SOUL.md", f"# Title\n{line}\n")
                self.assertEqual(self.errors(), [
                    f"profiles/alpha/SOUL.md:2: {TODO_MESSAGE} (1 in file); write the content before merge",
                ])

    def test_prose_and_near_misses_pass(self):
        for line in ("Leave no TODO: markers in a SOUL.", "todo: lower case", "TODO without a colon",
                     "TODOs: plural", "`TODO:` in code"):
            with self.subTest(line=line):
                self.write("profiles/alpha/SOUL.md", f"# Title\n{line}\n")
                self.write("profiles/alpha/AGENTS.md", f"# Title\n{line}\n")
                self.assertEqual(self.errors(), [])

    def test_heading_forms_fail(self):
        for line in ("# TODO: heading", "## TODO: level 2", "### TODO: level 3", "###### TODO: level 6",
                     "  ## TODO: indented heading", "> # TODO: quoted heading", "- ## TODO: heading in list"):
            with self.subTest(line=line):
                self.write("profiles/alpha/SOUL.md", f"# Title\n{line}\n")
                self.assertEqual(self.errors(), [
                    f"profiles/alpha/SOUL.md:2: {TODO_MESSAGE} (1 in file); write the content before merge",
                ])

    def test_bold_forms_fail(self):
        for line in ("**TODO:** bold", "**TODO**: colon outside", "__TODO:__ underscores",
                     "__TODO__: underscores, colon outside", "- **TODO:** in a list", "> __TODO:__ in a quote",
                     "## **TODO:** bold heading"):
            with self.subTest(line=line):
                self.write("profiles/beta/AGENTS.md", f"# Title\n{line}\n")
                self.assertEqual(self.errors(), [
                    f"profiles/beta/AGENTS.md:2: {TODO_MESSAGE} (1 in file); write the content before merge",
                ])

    def test_bom_on_first_line_does_not_hide_todo(self):
        for line in ("TODO: after a byte order mark", "# TODO: heading after a byte order mark"):
            with self.subTest(line=line):
                (self.root / "profiles/alpha/SOUL.md").write_bytes(b"\xef\xbb\xbf" + f"{line}\nText.\n".encode())
                self.assertEqual(self.errors(), [
                    f"profiles/alpha/SOUL.md:1: {TODO_MESSAGE} (1 in file); write the content before merge",
                ])

    def test_bom_with_clean_content_passes(self):
        (self.root / "profiles/alpha/SOUL.md").write_bytes(b"\xef\xbb\xbf" + CLEAN.encode())
        self.assertEqual(self.errors(), [])

    def test_mid_line_todo_passes(self):
        for line in ("the TODO: marker is checked", "see TODO: below", "# Heading about the TODO: marker",
                     "**Note:** see TODO: below", "- the TODO: marker in a list", "> quoted, see TODO: below",
                     "`**TODO:**` in code"):
            with self.subTest(line=line):
                self.write("profiles/alpha/SOUL.md", f"# Title\n{line}\n")
                self.write("profiles/alpha/AGENTS.md", f"# Title\n{line}\n")
                self.assertEqual(self.errors(), [])

    def test_todo_outside_soul_and_agents_passes(self):
        self.write("profiles/alpha/README.md", "TODO: readme\n")
        self.write("profiles/alpha/skills/some-skill/SKILL.md", "---\nname: some-skill\n---\n\nTODO: skill\n")
        self.assertEqual(self.errors(), [])

    def test_count_and_first_line(self):
        self.write("profiles/alpha/SOUL.md", "# Title\n\nText.\n- TODO: one\nText.\nTODO: two\n")
        self.assertEqual(self.errors(), [
            f"profiles/alpha/SOUL.md:4: {TODO_MESSAGE} (2 in file); write the content before merge",
        ])

    def test_multiple_offenders_all_reported(self):
        self.write("profiles/alpha/SOUL.draft.md", CLEAN)
        self.write("profiles/beta/AGENTS.draft.md", CLEAN)
        self.write("profiles/alpha/SOUL.md", "TODO: a\n")
        self.write("profiles/beta/SOUL.md", "x\nTODO: b\n")
        self.write("profiles/beta/AGENTS.md", "x\nx\n> TODO: c\n")
        self.assertEqual(self.errors(), [
            f"profiles/alpha/SOUL.draft.md: {DRAFT_MESSAGE}",
            f"profiles/beta/AGENTS.draft.md: {DRAFT_MESSAGE}",
            f"profiles/alpha/SOUL.md:1: {TODO_MESSAGE} (1 in file); write the content before merge",
            f"profiles/beta/SOUL.md:2: {TODO_MESSAGE} (1 in file); write the content before merge",
            f"profiles/beta/AGENTS.md:3: {TODO_MESSAGE} (1 in file); write the content before merge",
        ])

    def test_cli_fails_and_prints_message_when_a_draft_exists(self):
        self.write("profiles/alpha/SOUL.draft.md", CLEAN)
        (self.root / "skills").mkdir()
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Profile validation failed:", result.stderr)
        self.assertIn(f"- profiles/alpha/SOUL.draft.md: {DRAFT_MESSAGE}", result.stderr)


@unittest.skipIf(yaml is None, "PyYAML not installed")
class MissingProfileFileTest(unittest.TestCase):
    """A missing AGENTS.md or SOUL.md is reported once, and every other check still runs."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="validate-profiles-missing-test-"))
        (self.root / "skills").mkdir()
        (self.root / "scripts").mkdir()
        for name, boss in (("alpha", "principal"), ("beta", "alpha")):
            d = self.root / "profiles" / name
            d.mkdir(parents=True)
            (d / "profile.yaml").write_text(f"name: {name}\ndescription: {name} profile\nskills:\n  required: []\n"
                                            f"org:\n  division: Executive\n  reports_to: {boss}\n")
            for doc in ("SOUL.md", "AGENTS.md", "README.md", "CLAUDE.md"):
                (d / doc).write_text(CLEAN)
        (self.root / "ORG-CHART.md").write_text("# Org chart\n\n" + "".join(
            f"<!-- BEGIN GENERATED: {r} -->\n<!-- END GENERATED: {r} -->\n\n"
            for r in ("overview", "full", "divisions", "roster")))
        sync = subprocess.run([sys.executable, str(SCRIPTS / "sync_org.py"), str(self.root)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(sync.returncode, 0, sync.stderr)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def validate(self) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(self.root)],
                              capture_output=True, text=True, check=False)

    def test_synthetic_tree_passes(self):
        result = self.validate()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_agents_md_reported_once_and_other_checks_still_run(self):
        (self.root / "profiles/beta/AGENTS.md").unlink()
        (self.root / "profiles/alpha/SOUL.draft.md").write_text(CLEAN)  # an unrelated error in the same tree
        result = self.validate()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stderr.count("missing AGENTS.md"), 1)
        self.assertEqual(result.stderr.count("profiles/beta/AGENTS.md"), 0)
        self.assertEqual(result.stderr.splitlines(), [
            "Profile validation failed:",
            "- profiles/beta: missing AGENTS.md",
            f"- profiles/alpha/SOUL.draft.md: {DRAFT_MESSAGE}",
        ])

    def test_missing_soul_md_reported_once_and_other_checks_still_run(self):
        (self.root / "profiles/alpha/SOUL.md").unlink()
        (self.root / "profiles/beta/README.md").unlink()  # an unrelated error in the same tree
        result = self.validate()
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stderr.count("missing SOUL.md"), 1)
        self.assertEqual(result.stderr.count("profiles/alpha/SOUL.md"), 0)
        self.assertEqual(result.stderr.splitlines(), [
            "Profile validation failed:",
            "- profiles/alpha: missing SOUL.md",
            "- profiles/beta: missing README.md",
        ])


if __name__ == "__main__":
    unittest.main()
