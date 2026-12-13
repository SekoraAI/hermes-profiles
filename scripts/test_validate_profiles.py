#!/usr/bin/env python3
"""Tests for scripts/validate_profiles.py: the unfinished-draft and repo_access checks.

Run from the repo root (needs PyYAML, like validate_profiles.py itself):

    uv run --with pyyaml python -m unittest scripts/test_validate_profiles.py

Most tests build a small synthetic profiles/ tree in a temporary directory; no test writes
to the repo. A few tests read the repo itself, offline and relative to this script: the real
profiles pass the repo_access limits, and the validator's ceiling table and role-to-team map
match skills/agent-workforce-review/references/repo-access.md and the org chart.
"""
from __future__ import annotations

import re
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
            "and a change to the ceiling table in scripts/validate_profiles.py and in the instance's repo-access matrix",
        ])

    def test_read_above_ceiling_fails(self):
        self.write_profile("n8n-engineer", "workflows", "application, infrastructure")
        self.assertEqual(self.errors(), [
            "profiles/n8n-engineer/profile.yaml: repo_access.read: infrastructure, application above the read "
            "ceiling for n8n-engineer (Automation: profiles, workflows); going above a ceiling needs the owner's "
            "explicit approval and a change to the ceiling table in scripts/validate_profiles.py and in the instance's repo-access matrix",
        ])

    def test_role_without_a_row_gets_no_access(self):
        for write, read, key in (("profiles", "", "write"), ("", "website", "read")):
            with self.subTest(write=write, read=read):
                self.write_profile("new-role", write, read)
                value = write or read
                self.assertEqual(self.errors(), [
                    f"profiles/new-role/profile.yaml: repo_access.{key}: {value} above the {key} ceiling for "
                    "new-role (Executives and staff: none); going above a ceiling needs the owner's explicit "
                    "approval and a change to the ceiling table in scripts/validate_profiles.py and in the instance's repo-access matrix",
                ])

    def test_review_role_with_write_fails_on_the_ceiling(self):
        self.write_profile("security-engineer", "profiles", "", "true")
        self.assertEqual(self.errors(), [
            "profiles/security-engineer/profile.yaml: repo_access.write: profiles above the write ceiling for "
            "security-engineer (Quality & Security, verifier, cto: none); going above a ceiling needs the owner's "
            "explicit approval and a change to the ceiling table in scripts/validate_profiles.py and in the instance's repo-access matrix",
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


# --- Drift between the validator's tables and the documents they copy ----------------------
#
# The ceiling table lives twice: in scripts/validate_profiles.py and in
# skills/agent-workforce-review/references/repo-access.md ("Team ceilings"). The role-to-team
# map copies the org chart (the `org:` block in each profiles/<role>/profile.yaml). These
# tests read the two files from the repo (relative to this script, offline) and fail with a
# message that names each mismatch.

CEILING_DOC = Path("skills") / "agent-workforce-review" / "references" / "repo-access.md"
BACKTICKED = re.compile(r"`([^`]*)`")
CLASS_TOKEN = re.compile(r"^[a-z][a-z_-]*$")


def parse_ceiling_table(text: str) -> tuple[dict[str, tuple[frozenset, frozenset, frozenset]], list[str]]:
    """Read the "Team ceilings" table: {row label: (write, write and read, roles named)}.

    Tolerant on wording, strict on class names: every backticked single word in the Write
    and Read columns must be one of the six classes. A cell without class names reads as
    none ("none...", "none beyond write") or as all six ("all six classes", "the classes
    they review"); any other cell is reported. Returns the rows and a list of problems.
    """
    rows: dict[str, tuple[frozenset, frozenset, frozenset]] = {}
    problems: list[str] = []
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == "## Team ceilings")
    except StopIteration:
        return rows, ["no '## Team ceilings' section"]
    table = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if line.startswith("|"):
            table.append(line)
    if len(table) < 3:
        return rows, ["no ceiling table under '## Team ceilings'"]

    def classes(cell: str, label: str, column: str) -> frozenset:
        found = set()
        for token in BACKTICKED.findall(cell):
            if not CLASS_TOKEN.match(token):
                continue  # e.g. `review_only: true`
            if token not in validate_profiles.REPO_CLASSES:
                problems.append(f"{label}: {column}: {token!r} is not one of the six classes")
            else:
                found.add(token)
        if found:
            return frozenset(found)
        lowered = cell.strip().lower()
        if "all six classes" in lowered or "the classes they review" in lowered:
            return frozenset(validate_profiles.REPO_CLASSES)
        if lowered.startswith("none"):
            return frozenset()
        problems.append(f"{label}: {column}: cannot read {cell.strip()!r}")
        return frozenset()

    for line in table[2:]:  # skip the header and the |---| line
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3:
            problems.append(f"row {line!r}: expected 3 columns, found {len(cells)}")
            continue
        raw_label, write_cell, read_cell = cells
        named = frozenset(t for t in BACKTICKED.findall(raw_label) if CLASS_TOKEN.match(t))
        label = re.sub(r"\s*\([^)]*\)\s*$", "", raw_label).replace("`", "").strip()
        write = classes(write_cell, label, "Write")
        read = classes(read_cell, label, "Read")
        rows[label] = (write, write | read, named)
    return rows, problems


def ceiling_mismatches(rows: dict[str, tuple[frozenset, frozenset, frozenset]]) -> list[str]:
    """Compare the document's rows with REPO_ACCESS_TEAM_CEILINGS, team by team, class by class."""
    out: list[str] = []
    code = validate_profiles.REPO_ACCESS_TEAM_CEILINGS
    for team in sorted(set(code) - set(rows)):
        out.append(f"{team}: in scripts/validate_profiles.py, missing from {CEILING_DOC}")
    for team in sorted(set(rows) - set(code)):
        out.append(f"{team}: in {CEILING_DOC}, missing from scripts/validate_profiles.py")
    for team in sorted(set(code) & set(rows)):
        code_write, code_read = code[team]
        doc_write, doc_read, _ = rows[team]
        for column, in_code, in_doc in (("write", code_write, doc_write),
                                        ("read (write included)", code_write | code_read, doc_read)):
            for cls in validate_profiles.REPO_CLASSES:
                if (cls in in_code) != (cls in in_doc):
                    where = "scripts/validate_profiles.py" if cls in in_code else str(CEILING_DOC)
                    out.append(f"{team}: {column} ceiling: {cls!r} only in {where}")
    return out


def role_team_mismatches(role_teams: dict[str, str], org_of: dict[str, dict],
                         rows: dict[str, tuple[frozenset, frozenset, frozenset]]) -> list[str]:
    """Check each role's ceiling row in REPO_ACCESS_ROLE_TEAMS against the org chart.

    A row label is one team ("Delivery"), several ("Architecture & Planning, Data & ML") or
    teams plus roles ("Quality & Security, verifier, cto"). A role fits its row when its
    `org.team` is one of the label's parts, or when the document names the role in that row
    (`brand-designer` under Marketing).
    """
    out: list[str] = []
    for role, row in sorted(role_teams.items()):
        org = org_of.get(role)
        if org is None:
            out.append(f"{role}: in REPO_ACCESS_ROLE_TEAMS but has no org: block (no such profile?)")
            continue
        parts = {p.strip() for p in row.split(",")}
        team = org.get("team")
        named = rows.get(row, (frozenset(), frozenset(), frozenset()))[2]
        if team in parts or role in parts or role in named:
            continue
        out.append(
            f"{role}: REPO_ACCESS_ROLE_TEAMS puts it in {row!r}, but its org chart team is "
            f"{team!r} (division {org.get('division')!r})"
        )
    return out


@unittest.skipIf(yaml is None, "PyYAML not installed")
class RepoAccessDriftTest(unittest.TestCase):
    """The validator's tables match repo-access.md and the org chart."""

    def setUp(self):
        self.repo = SCRIPTS.parent
        self.doc = (self.repo / CEILING_DOC).read_text()

    def org_blocks(self) -> dict[str, dict]:
        out = {}
        for path in sorted((self.repo / "profiles").glob("*/profile.yaml")):
            org = validate_profiles.load_yaml(path).get("org")
            if isinstance(org, dict):
                out[path.parent.name] = org
        return out

    def test_ceiling_table_parses(self):
        rows, problems = parse_ceiling_table(self.doc)
        self.assertEqual(problems, [], "repo-access.md ceiling table:\n" + "\n".join(problems))
        self.assertTrue(rows)

    def test_ceiling_table_matches_validator(self):
        rows, _ = parse_ceiling_table(self.doc)
        mismatches = ceiling_mismatches(rows)
        self.assertEqual(mismatches, [], "ceiling tables differ:\n" + "\n".join(mismatches))

    def test_role_teams_match_org_chart(self):
        rows, _ = parse_ceiling_table(self.doc)
        mismatches = role_team_mismatches(validate_profiles.REPO_ACCESS_ROLE_TEAMS, self.org_blocks(), rows)
        self.assertEqual(mismatches, [], "role-to-team map differs from the org chart:\n" + "\n".join(mismatches))

    def test_review_roles_sit_in_the_review_row(self):
        for role in validate_profiles.REPO_ACCESS_REVIEW_ROLES:
            with self.subTest(role=role):
                self.assertIn(role, validate_profiles.REPO_ACCESS_ROLE_TEAMS, f"{role}: review role without a ceiling row")
                row = validate_profiles.REPO_ACCESS_ROLE_TEAMS[role]
                self.assertEqual(validate_profiles.REPO_ACCESS_TEAM_CEILINGS[row][0], frozenset(),
                                 f"{role}: review role in a row with a write ceiling")

    def test_a_changed_document_cell_is_named(self):
        changed = self.doc.replace("| Automation | `workflows`, `profiles` |", "| Automation | `workflows` |")
        self.assertNotEqual(changed, self.doc)
        rows, problems = parse_ceiling_table(changed)
        self.assertEqual(problems, [])
        self.assertEqual(ceiling_mismatches(rows),
                         ["Automation: write ceiling: 'profiles' only in scripts/validate_profiles.py",
                          "Automation: read (write included) ceiling: 'profiles' only in "
                          "scripts/validate_profiles.py"])

    def test_an_unknown_class_in_the_document_is_named(self):
        changed = self.doc.replace("| Content Studio | `profiles`, `website` |",
                                   "| Content Studio | `profiles`, `websites` |")
        self.assertNotEqual(changed, self.doc)
        _, problems = parse_ceiling_table(changed)
        self.assertIn("Content Studio: Write: 'websites' is not one of the six classes", problems)

    def test_a_missing_row_is_named(self):
        changed = "\n".join(line for line in self.doc.splitlines() if not line.startswith("| Content Studio |"))
        rows, _ = parse_ceiling_table(changed)
        self.assertIn(f"Content Studio: in scripts/validate_profiles.py, missing from {CEILING_DOC}",
                      ceiling_mismatches(rows))

    def test_a_role_in_the_wrong_row_is_named(self):
        rows, _ = parse_ceiling_table(self.doc)
        role_teams = dict(validate_profiles.REPO_ACCESS_ROLE_TEAMS, writer="Delivery")
        self.assertEqual(role_team_mismatches(role_teams, self.org_blocks(), rows), [
            "writer: REPO_ACCESS_ROLE_TEAMS puts it in 'Delivery', but its org chart team is "
            "'Content Studio' (division 'Marketing & Content')",
        ])


if __name__ == "__main__":
    unittest.main()
