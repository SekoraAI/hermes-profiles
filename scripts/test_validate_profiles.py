#!/usr/bin/env python3
"""Tests for scripts/validate_profiles.py: the unfinished-draft and repo_access checks.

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


GOOD_REPO_ACCESS = "repo_access:\n  write: [profiles, plugins]\n  read: [website, application]\n  review_only: false\n"
PROFILE_HEAD = 'description: "Test profile"\nskills:\n  required: []\n'


@unittest.skipIf(yaml is None, "PyYAML not installed")
class RepoAccessTest(unittest.TestCase):
    """The repo_access block in profile.yaml: one bad fixture per rule."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="validate-profiles-test-"))
        self.write_profile("alpha", GOOD_REPO_ACCESS)
        self.write_profile("beta", "repo_access:\n  write: []\n  read: []\n  review_only: false\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write_profile(self, name: str, block: str) -> None:
        path = self.root / "profiles" / name / "profile.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(PROFILE_HEAD + block)

    def errors(self) -> list[str]:
        return validate_profiles.check_repo_access(self.root)

    def test_good_blocks_pass(self):
        self.assertEqual(self.errors(), [])

    def test_review_only_with_empty_write_and_all_classes_read_passes(self):
        classes = ", ".join(validate_profiles.REPO_CLASSES)
        self.write_profile("alpha", f"repo_access:\n  write: []\n  read: [{classes}]\n  review_only: true\n")
        self.assertEqual(self.errors(), [])

    def test_every_class_in_the_vocabulary_passes(self):
        self.assertEqual(validate_profiles.REPO_CLASSES,
                         ("profiles", "plugins", "website", "workflows", "infrastructure", "application"))
        for name in validate_profiles.REPO_CLASSES:
            with self.subTest(name=name):
                self.write_profile("alpha", f"repo_access:\n  write: [{name}]\n  read: []\n  review_only: false\n")
                self.assertEqual(self.errors(), [])

    def test_missing_block_fails(self):
        self.write_profile("alpha", "")
        self.assertEqual(self.errors(), [
            "profiles/alpha/profile.yaml: repo_access: missing; every profile declares write, read and review_only",
        ])

    def test_block_not_a_mapping_fails(self):
        for value in ("[profiles]", "none", "true"):
            with self.subTest(value=value):
                self.write_profile("alpha", f"repo_access: {value}\n")
                self.assertEqual(self.errors(), [
                    "profiles/alpha/profile.yaml: repo_access: must be a mapping with write, read and review_only",
                ])

    def test_each_missing_key_fails(self):
        for key in ("write", "read", "review_only"):
            with self.subTest(key=key):
                lines = [line for line in GOOD_REPO_ACCESS.splitlines() if not line.strip().startswith(f"{key}:")]
                self.write_profile("alpha", "\n".join(lines) + "\n")
                self.assertEqual(self.errors(), [f"profiles/alpha/profile.yaml: repo_access.{key}: required"])

    def test_unknown_key_fails(self):
        self.write_profile("alpha", GOOD_REPO_ACCESS + "  admin: [profiles]\n")
        self.assertEqual(self.errors(), [
            "profiles/alpha/profile.yaml: repo_access.admin: unknown key; only write, read and review_only are allowed",
        ])

    def test_write_or_read_not_a_list_of_strings_fails(self):
        for key in ("write", "read"):
            for value in ("profiles", "[profiles, 3]", "[true]", "{profiles: true}", "null"):
                with self.subTest(key=key, value=value):
                    block = GOOD_REPO_ACCESS.replace(
                        "write: [profiles, plugins]" if key == "write" else "read: [website, application]",
                        f"{key}: {value}",
                    )
                    self.write_profile("alpha", block)
                    self.assertEqual(self.errors(), [
                        f"profiles/alpha/profile.yaml: repo_access.{key}: "
                        "must be a list of class names (strings); [] when none",
                    ])

    def test_review_only_not_a_bool_fails(self):
        for value in ('"false"', "0", "[]", "null"):
            with self.subTest(value=value):
                self.write_profile("alpha", GOOD_REPO_ACCESS.replace("review_only: false", f"review_only: {value}"))
                self.assertEqual(self.errors(), [
                    "profiles/alpha/profile.yaml: repo_access.review_only: must be true or false",
                ])

    def test_class_outside_the_vocabulary_fails(self):
        for value in ("docs", "Profiles", "client", "all", ""):
            with self.subTest(value=value):
                self.write_profile("alpha", f"repo_access:\n  write: []\n  read: ['{value}']\n  review_only: false\n")
                self.assertEqual(self.errors(), [
                    f"profiles/alpha/profile.yaml: repo_access.read: {value!r} is not a repo class; use one of "
                    "profiles, plugins, website, workflows, infrastructure, application",
                ])

    def test_path_host_or_address_fails(self):
        for value in ("example-org/profiles", "profiles.git", "git@example", "ssh:profiles", "./profiles"):
            with self.subTest(value=value):
                self.write_profile("alpha", f"repo_access:\n  write: ['{value}']\n  read: []\n  review_only: false\n")
                self.assertEqual(self.errors(), [
                    f"profiles/alpha/profile.yaml: repo_access.write: {value!r} contains '/', '.', '@' or ':'; "
                    "declare a class name, never a repository path, host or address",
                ])

    def test_review_only_with_write_access_fails(self):
        self.write_profile("alpha", "repo_access:\n  write: [profiles]\n  read: [plugins]\n  review_only: true\n")
        self.assertEqual(self.errors(), [
            "profiles/alpha/profile.yaml: repo_access: review_only is true, so write must be []",
        ])

    def test_invalid_or_missing_profile_yaml_is_left_to_the_main_checks(self):
        (self.root / "profiles/alpha/profile.yaml").write_text("repo_access: [unclosed\n")
        (self.root / "profiles/beta/profile.yaml").unlink()
        self.assertEqual(self.errors(), [])

    def test_several_profiles_all_reported_in_order(self):
        self.write_profile("alpha", "")
        self.write_profile("beta", "repo_access:\n  write: [website]\n  read: [nope]\n  review_only: true\n")
        self.assertEqual(self.errors(), [
            "profiles/alpha/profile.yaml: repo_access: missing; every profile declares write, read and review_only",
            "profiles/beta/profile.yaml: repo_access.read: 'nope' is not a repo class; use one of "
            "profiles, plugins, website, workflows, infrastructure, application",
            "profiles/beta/profile.yaml: repo_access: review_only is true, so write must be []",
        ])

    def test_cli_fails_and_names_the_file_and_rule(self):
        self.write_profile("alpha", "")
        (self.root / "skills").mkdir()
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "- profiles/alpha/profile.yaml: repo_access: missing; every profile declares write, read and review_only",
            result.stderr,
        )

    def test_real_repo_profiles_pass(self):
        repo = SCRIPTS.parent
        self.assertTrue((repo / "profiles").is_dir())
        self.assertEqual(validate_profiles.check_repo_access(repo), [])

    def test_forbidden_character_in_read_fails(self):
        for value in ("example-org/website", "website.git", "user@website", "host:website"):
            with self.subTest(value=value):
                self.write_profile("alpha", f"repo_access:\n  write: []\n  read: ['{value}']\n  review_only: false\n")
                self.assertEqual(self.errors(), [
                    f"profiles/alpha/profile.yaml: repo_access.read: {value!r} contains '/', '.', '@' or ':'; "
                    "declare a class name, never a repository path, host or address",
                ])


ALL_CLASSES = "profiles, plugins, website, workflows, infrastructure, application"


@unittest.skipIf(yaml is None, "PyYAML not installed")
class RepoAccessLimitsTest(unittest.TestCase):
    """Ceilings, review roles and duplicates: one bad fixture per rule."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="validate-profiles-test-"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write_profile(self, name: str, write: str, read: str, review_only: str = "false") -> None:
        path = self.root / "profiles" / name / "profile.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            PROFILE_HEAD + f"repo_access:\n  write: [{write}]\n  read: [{read}]\n  review_only: {review_only}\n"
        )

    def errors(self) -> list[str]:
        return validate_profiles.check_repo_access_limits(self.root)

    def test_declarations_at_the_ceiling_pass(self):
        self.write_profile("platform-engineer", "profiles, plugins, website, infrastructure", "workflows, application")
        self.write_profile("backend-engineer", "profiles, plugins, website, application", "workflows")
        self.write_profile("automation-manager", "profiles, workflows", "")
        self.write_profile("technical-writer", "profiles, plugins", "website, application")
        self.write_profile("writer", "profiles, website", "")
        self.write_profile("seo-specialist", "website", "")
        self.write_profile("data-engineer", "application", "profiles, plugins")
        self.write_profile("reviewer", "", ALL_CLASSES, "true")
        self.write_profile("ceo", "", "")
        self.assertEqual(self.errors(), [])

    def test_write_above_ceiling_fails(self):
        self.write_profile("writer", "profiles, website, plugins", "")
        self.assertEqual(self.errors(), [
            "profiles/writer/profile.yaml: repo_access.write: plugins above the write ceiling for writer "
            "(Content Studio: profiles, website); going above a ceiling needs the owner's explicit approval "
            "and a change to the ceiling table in scripts/validate_profiles.py",
        ])

    def test_read_above_ceiling_fails(self):
        self.write_profile("n8n-engineer", "workflows", "application, infrastructure")
        self.assertEqual(self.errors(), [
            "profiles/n8n-engineer/profile.yaml: repo_access.read: infrastructure, application above the read "
            "ceiling for n8n-engineer (Automation: profiles, workflows); going above a ceiling needs the owner's "
            "explicit approval and a change to the ceiling table in scripts/validate_profiles.py",
        ])

    def test_role_without_a_row_gets_no_access(self):
        for write, read, key in (("profiles", "", "write"), ("", "website", "read")):
            with self.subTest(write=write, read=read):
                self.write_profile("new-role", write, read)
                value = write or read
                self.assertEqual(self.errors(), [
                    f"profiles/new-role/profile.yaml: repo_access.{key}: {value} above the {key} ceiling for "
                    "new-role (Executives and staff: none); going above a ceiling needs the owner's explicit "
                    "approval and a change to the ceiling table in scripts/validate_profiles.py",
                ])

    def test_review_role_with_write_fails_on_the_ceiling(self):
        self.write_profile("security-engineer", "profiles", "", "true")
        self.assertEqual(self.errors(), [
            "profiles/security-engineer/profile.yaml: repo_access.write: profiles above the write ceiling for "
            "security-engineer (Quality & Security, verifier, cto: none); going above a ceiling needs the owner's "
            "explicit approval and a change to the ceiling table in scripts/validate_profiles.py",
        ])

    def test_review_role_with_review_only_false_fails(self):
        for role in ("reviewer", "security-engineer", "qa-engineer", "verifier", "cto"):
            with self.subTest(role=role):
                self.write_profile(role, "", ALL_CLASSES, "false")
                self.assertEqual(self.errors(), [
                    f"profiles/{role}/profile.yaml: repo_access.review_only: {role} is a review role, "
                    "so review_only must be true",
                ])
                (self.root / "profiles" / role / "profile.yaml").unlink()

    def test_other_roles_may_have_review_only_false(self):
        self.write_profile("debugger", "profiles", "workflows", "false")
        self.assertEqual(self.errors(), [])

    def test_duplicate_class_in_a_list_fails(self):
        for write, read, key in (("profiles, plugins, profiles", "", "write"), ("", "website, website", "read")):
            with self.subTest(key=key):
                self.write_profile("technical-writer", write, read)
                value = "profiles" if key == "write" else "website"
                self.assertEqual(self.errors(), [
                    f"profiles/technical-writer/profile.yaml: repo_access.{key}: {value!r} is listed more than once",
                ])

    def test_class_in_both_write_and_read_fails(self):
        self.write_profile("technical-writer", "profiles, plugins", "plugins, website")
        self.assertEqual(self.errors(), [
            "profiles/technical-writer/profile.yaml: repo_access: 'plugins' is in both write and read; "
            "list it only in write (write implies read)",
        ])

    def test_malformed_blocks_are_left_to_check_repo_access(self):
        path = self.root / "profiles" / "reviewer" / "profile.yaml"
        path.parent.mkdir(parents=True)
        for block in ("", "repo_access: none\n", "repo_access:\n  write: profiles\n  read: [nope]\n  review_only: true\n"):
            with self.subTest(block=block):
                path.write_text(PROFILE_HEAD + block)
                self.assertEqual(self.errors(), [])

    def test_ceiling_table_is_path_free_and_complete(self):
        tables = validate_profiles.REPO_ACCESS_TEAM_CEILINGS
        self.assertIn(validate_profiles.REPO_ACCESS_DEFAULT_TEAM, tables)
        for team, (write, read) in tables.items():
            with self.subTest(team=team):
                self.assertLessEqual(write | read, set(validate_profiles.REPO_CLASSES))
        for role, team in validate_profiles.REPO_ACCESS_ROLE_TEAMS.items():
            with self.subTest(role=role):
                self.assertIn(team, tables)
        for role in validate_profiles.REPO_ACCESS_REVIEW_ROLES:
            with self.subTest(role=role):
                write, _ = tables[validate_profiles.REPO_ACCESS_ROLE_TEAMS[role]]
                self.assertEqual(write, frozenset())

    def test_every_role_in_the_table_is_a_real_profile(self):
        repo = SCRIPTS.parent
        for role in validate_profiles.REPO_ACCESS_ROLE_TEAMS:
            with self.subTest(role=role):
                self.assertTrue((repo / "profiles" / role / "profile.yaml").is_file())

    def test_cli_fails_on_a_limit(self):
        self.write_profile("reviewer", "", ALL_CLASSES, "false")
        (self.root / "skills").mkdir()
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "- profiles/reviewer/profile.yaml: repo_access.review_only: reviewer is a review role, "
            "so review_only must be true",
            result.stderr,
        )

    def test_real_repo_profiles_pass(self):
        repo = SCRIPTS.parent
        self.assertTrue((repo / "profiles").is_dir())
        self.assertEqual(validate_profiles.check_repo_access_limits(repo), [])


if __name__ == "__main__":
    unittest.main()
