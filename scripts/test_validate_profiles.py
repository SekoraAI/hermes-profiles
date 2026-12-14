#!/usr/bin/env python3
"""Tests for scripts/validate_profiles.py: the unfinished-draft check and the `install` key
(its value, misspellings, an `install` key below the top level, and a `hooks/` folder
without top-level `install: manual`).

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
class RootMarkdownTest(unittest.TestCase):
    """check_root_markdown: links and anchors in top-level *.md, README.md's Where to start table."""

    README = ("# Hermes profiles\n\nSee [install](INSTALL.md#update), [the roster](#roster), [chart](ORG-CHART.yaml),\n"
              "[profiles](profiles/) and [the web](https://example.com/x.md#nope) or <mailto:a@b.c>.\n\n"
              "## Roster\n\n## Where to start\n\n| You want to… | Start with |\n|---|---|\n"
              "| Ship it | alpha → beta |\n| Ask around | gamma (or alpha first) |\n\n## Install\n")

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="validate-root-md-test-"))
        for name in ("alpha", "beta"):
            (self.root / "profiles" / name).mkdir(parents=True)
        self.write("README.md", self.README)
        self.write("INSTALL.md", "# Install\n\n## Update\n\nBack to [the README](README.md#where-to-start).\n")
        self.write("ORG-CHART.yaml", "schema_version: 1\n")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def errors(self) -> list[str]:
        return validate_profiles.check_root_markdown(self.root)

    def test_clean_tree_passes(self):
        self.assertEqual(self.errors(), [])

    def test_missing_link_target_fails(self):
        self.write("CONTRIBUTING.md", "# Contributing\n\nRead [the guide](docs/guide.md).\n")
        self.assertEqual(self.errors(), [
            "CONTRIBUTING.md:3: link 'docs/guide.md': 'docs/guide.md' does not exist in the repository",
        ])

    def test_wrong_case_target_fails(self):
        self.write("CONTRIBUTING.md", "# Contributing\n\nRead [install](install.md).\n")
        self.assertEqual(self.errors(), [
            "CONTRIBUTING.md:3: link 'install.md': 'install.md' does not exist in the repository",
        ])

    def test_broken_anchor_in_same_file_fails(self):
        self.write("CONTRIBUTING.md", "# Contributing\n\n## Checks\n\nSee [checks](#checks) and [x](#check).\n")
        self.assertEqual(self.errors(), [
            "CONTRIBUTING.md:5: link '#check': no heading with anchor '#check' in CONTRIBUTING.md",
        ])

    def test_broken_anchor_in_other_file_fails(self):
        self.write("AGENTS.md", "# Agents\n\nSee [update](INSTALL.md#updates).\n")
        self.assertEqual(self.errors(), [
            "AGENTS.md:3: link 'INSTALL.md#updates': no heading with anchor '#updates' in INSTALL.md",
        ])

    def test_github_slugs_and_duplicates(self):
        self.write("AGENTS.md", "# Agents\n\n## The `install` key: what's new?\n\n## Notes\n\n## Notes\n\n"
                                "[a](#the-install-key-whats-new) [b](#notes) [c](#notes-1) [d](#notes-2)\n")
        self.assertEqual(self.errors(), ["AGENTS.md:9: link '#notes-2': no heading with anchor '#notes-2' in AGENTS.md"])

    def test_links_in_fenced_blocks_and_inline_code_are_ignored(self):
        self.write("AGENTS.md", "# Agents\n\n```md\n[x](missing.md)\n[y](#nowhere)\n```\n\n~~~\n[z](gone/)\n~~~\n\n"
                                "Write `[x](missing.md)` like this; ``[y](#nowhere)`` too.\n")
        self.assertEqual(self.errors(), [])

    def test_directory_links_pass_when_the_directory_exists(self):
        self.write("AGENTS.md", "# Agents\n\n[ok](profiles/alpha/) [ok too](profiles) [bad](profiles/zeta/)\n")
        self.assertEqual(self.errors(), [
            "AGENTS.md:3: link 'profiles/zeta/': 'profiles/zeta/' does not exist in the repository",
        ])

    def test_link_outside_the_repository_fails(self):
        self.write("AGENTS.md", "# Agents\n\n[up](../README.md)\n")
        self.assertEqual(self.errors(), ["AGENTS.md:3: link '../README.md': '../README.md' does not exist in the repository"])

    def test_reference_definitions_are_checked(self):
        self.write("AGENTS.md", "# Agents\n\nSee [the guide][g].\n\n[g]: docs/guide.md\n")
        self.assertEqual(self.errors(), ["AGENTS.md:5: link 'docs/guide.md': 'docs/guide.md' does not exist in the repository"])

    def test_footnote_definitions_and_query_strings_are_not_false_alarms(self):
        self.write("AGENTS.md", "# Agents\n\nSee [install](INSTALL.md?plain=1#update).[^1]\n\n[^1]: a footnote, not a file\n")
        self.assertEqual(self.errors(), [])

    def test_decoded_targets_cannot_start_a_new_log_line(self):
        # %0A decodes to a line break; echoed raw, the next CI log line would be an Actions command.
        self.write("AGENTS.md", "# Agents\n\n[x](a%0A::error::x) [y](#b%0A::add-mask::z) [z](" + "c" * 300 + ".md)\n")
        errors = self.errors()
        self.assertEqual(len(errors), 3)
        self.assertIn("link 'a\\n::error::x': 'a\\n::error::x' does not exist", errors[0])
        self.assertIn("no heading with anchor '#b\\n::add-mask::z'", errors[1])
        self.assertIn("'" + "c" * 120 + "...'", errors[2])
        self.assertLess(len(errors[2]), 400)
        (self.root / "skills").mkdir()
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("::error::x", result.stderr)
        self.assertFalse([l for l in (result.stdout + result.stderr).splitlines() if l.startswith("::")])

    def test_over_long_lines_are_reported_not_scanned(self):
        long_line = "](" * 10000  # quadratic for the link regex if it were scanned
        self.write("AGENTS.md", "# Agents\n\n" + long_line + "\n\n[ok](INSTALL.md)\n")
        self.assertEqual(self.errors(), [
            f"AGENTS.md:3: line is {len(long_line)} characters long; links are not checked on lines "
            f"over {validate_profiles.MAX_LINE} characters, wrap it",
        ])

    def test_where_to_start_row_with_unknown_profile_fails(self):
        self.write("README.md", self.README.replace("| Ask around | gamma (or alpha first) |", "| Ask around | gamma |"))
        self.assertEqual(self.errors(), [
            "README.md:13: `Where to start` row 'Ask around' names no existing profile under profiles/ "
            "(Start with: 'gamma')",
        ])

    def test_where_to_start_row_with_an_existing_profile_passes(self):
        # "gamma" does not exist, but the row also names alpha: at least one is enough.
        self.assertIn("gamma (or alpha first)", self.README)
        self.assertEqual(self.errors(), [])

    def test_where_to_start_row_with_backticked_names_passes(self):
        # The cell is read raw, as sync_org.py reads it, so inline code does not hide the names.
        self.write("README.md", self.README.replace("| Ask around | gamma (or alpha first) |",
                                                    "| Ask around | `gamma` → `beta` |"))
        self.assertEqual(self.errors(), [])

    def test_where_to_start_table_missing_fails(self):
        self.write("README.md", self.README.replace("## Where to start", "## Elsewhere"))
        self.assertEqual(self.errors(), [
            "INSTALL.md:5: link 'README.md#where-to-start': no heading with anchor '#where-to-start' in README.md",
            "README.md: no `## Where to start` table rows found",
        ])

    def test_cli_reports_a_broken_link(self):
        self.write("CONTRIBUTING.md", "# Contributing\n\nRead [the guide](docs/guide.md).\n")
        (self.root / "skills").mkdir()
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(self.root)],
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("- CONTRIBUTING.md:3: link 'docs/guide.md': 'docs/guide.md' does not exist in the repository",
                      result.stderr)

    # Deliberate: the one test that reads the real repository. It repeats the CI validator step, so a
    # README edit that breaks a link fails here too; that keeps a local test run honest without CI.
    def test_real_repository_passes(self):
        self.assertEqual(validate_profiles.check_root_markdown(SCRIPTS.parent), [])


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
class InstallKeyTest(unittest.TestCase):
    """The top-level `install` key: `manual` or absent; anything else, or a misspelled key, is an error."""

    REL = "profiles/alpha/profile.yaml"

    def errors(self, text: str) -> list[str]:
        root = Path(tempfile.mkdtemp(prefix="validate-install-test-"))
        try:
            path = root / "profile.yaml"
            path.write_text("description: x\n" + text + "skills:\n  required: []\n")
            return validate_profiles.check_install_key(validate_profiles.load_yaml(path), self.REL)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_absent_and_manual_pass(self):
        for text in ("", "install: manual\n", "install: \"manual\"\n", "install: 'manual'\n",
                     "install: manual   # set up by hand\n", "install: manual\r\n"):
            with self.subTest(text=text):
                self.assertEqual(self.errors(text), [])

    def test_other_values_fail(self):
        for text, shown in (("install: Manual\n", "'Manual'"), ("install: 'manual '\n", "'manual '"),
                            ("install: auto\n", "'auto'"), ("install: true\n", "True"), ("install:\n", "None"),
                            ("install: [manual]\n", "['manual']"), ("install: {mode: manual}\n", "{'mode': 'manual'}"),
                            ("install: manual# no space\n", "'manual# no space'")):
            with self.subTest(text=text):
                self.assertEqual(self.errors(text),
                                 [f"{self.REL}: install: must be `manual` or left out (found {shown})"])

    def test_misspelled_key_fails(self):
        for key in ("Install", "instal", "installation", "INSTALL", "install_mode"):
            with self.subTest(key=key):
                self.assertEqual(self.errors(f"{key}: manual\n"),
                                 [f"{self.REL}: `{key}`: unknown key; did you mean `install: manual`?"])

    def test_cli_reports_a_bad_value(self):
        root = Path(tempfile.mkdtemp(prefix="validate-install-cli-"))
        try:
            d = root / "profiles" / "alpha"
            d.mkdir(parents=True)
            (d / "profile.yaml").write_text("description: x\ninstall: manaul\nskills:\n  required: []\n")
            (root / "skills").mkdir()
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(root)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"- {self.REL}: install: must be `manual` or left out (found 'manaul')", result.stderr)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    # ------------------------------------------------------------ install key below the top level

    def test_nested_install_key_fails(self):
        cases = (
            ("skills:\n  install: manual\n  required: []\n", "skills.install"),
            ("org:\n  division: x\n  install: manual\n", "org.install"),
            ("org:\n  meta:\n    Install: manual\n", "org.meta.Install"),
            ("extra:\n  - install: manual\n", "extra[0].install"),
            ("extra:\n  installs: manual\n", "extra.installs"),
        )
        for text, where in cases:
            with self.subTest(text=text):
                root = Path(tempfile.mkdtemp(prefix="validate-install-nested-"))
                try:
                    path = root / "profile.yaml"
                    path.write_text("description: x\n" + text)
                    data = validate_profiles.load_yaml(path)
                    self.assertIn(f"{self.REL}: `{where}`: an install key is read only at the top level; "
                                  "write `install: manual` with no indentation",
                                  validate_profiles.check_install_key(data, self.REL))
                finally:
                    shutil.rmtree(root, ignore_errors=True)

    def test_nested_lookalike_values_pass(self):
        # Words that only contain "install" as a value, or a key that does not start with it, are fine.
        data = {"description": "install: manual is set by hand", "org": {"tagline": "install guide"},
                "skills": {"required": ["installer"]}, "notes": {"reinstall": "x"}}
        self.assertEqual(validate_profiles.check_install_key(data, self.REL), [])

    def test_indented_install_line_fails(self):
        cases = (
            "description: >-\n  Some text.\n  install: manual\nskills:\n  required: []\n",
            "description: x\nskills:\n  required: []\n  install: manual\n",
            "description: x\nextra:\n  - install: manual\n",
            "description: x\nextra:\n\t'install': manual\n",
        )
        for text in cases:
            with self.subTest(text=text):
                errors = validate_profiles.check_install_lines(text, self.REL)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("indented `install` line", errors[0])

    def test_top_level_install_line_passes_the_line_check(self):
        text = "description: >-\n  Installed by hand.\ninstall: manual\nskills:\n  required: []\n"
        self.assertEqual(validate_profiles.check_install_lines(text, self.REL), [])

    # ------------------------------------------------------------ hooks/ needs install: manual

    def test_hooks_folder_needs_install_manual(self):
        root = Path(tempfile.mkdtemp(prefix="validate-install-hooks-"))
        try:
            profile = root / "alpha"
            (profile / "hooks").mkdir(parents=True)
            for data in ({}, {"install": "Manual"}, {"skills": {"install": "manual"}}):
                with self.subTest(data=data):
                    self.assertEqual(validate_profiles.check_hooks_need_manual(profile, data, self.REL),
                                     [f"{self.REL}: the profile has a hooks/ folder, so it needs top-level "
                                      "`install: manual` (hooks are wired and approved by hand; its README says how)"])
            self.assertEqual(validate_profiles.check_hooks_need_manual(profile, {"install": "manual"}, self.REL), [])
            (profile / "hooks").rmdir()
            self.assertEqual(validate_profiles.check_hooks_need_manual(profile, {}, self.REL), [])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_hooks_need_a_raw_top_level_install_line(self):
        # The installer reads raw top-level lines; YAML can set the parsed key without one.
        root = Path(tempfile.mkdtemp(prefix="validate-install-raw-"))
        try:
            profile = root / "alpha"
            (profile / "hooks").mkdir(parents=True)
            path = profile / "profile.yaml"
            # A merge key is already refused when the file is loaded (the strict loader has no merge).
            path.write_text("base: &base\n  install: manual\n<<: *base\ndescription: x\n")
            with self.assertRaises(ValueError):
                validate_profiles.load_yaml(path)
            refused = (
                "{description: x, install: manual, skills: {required: []}}\n",         # flow style
                "? install\n: manual\ndescription: x\n",                               # explicit key
            )
            for text in refused:
                with self.subTest(text=text):
                    path.write_text(text)
                    data = validate_profiles.load_yaml(path)
                    self.assertEqual(data.get("install"), "manual")  # YAML sees the key ...
                    self.assertEqual(len(validate_profiles.check_hooks_need_manual(profile, data, self.REL, text)), 1)
            for text in ("install: manual\n", "install: 'manual'  # by hand\r\n", "\"install\": \"manual\"\n"):
                with self.subTest(text=text):
                    path.write_text("description: x\n" + text)
                    data = validate_profiles.load_yaml(path)
                    self.assertEqual(validate_profiles.check_hooks_need_manual(profile, data, self.REL,
                                                                              path.read_text()), [])
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_cli_reports_hooks_without_manual_and_an_indented_key(self):
        root = Path(tempfile.mkdtemp(prefix="validate-install-cli-hooks-"))
        try:
            d = root / "profiles" / "alpha"
            (d / "hooks").mkdir(parents=True)
            (d / "hooks" / "guard.py").write_text("#!/usr/bin/env python3\n")
            (d / "profile.yaml").write_text("description: x\nskills:\n  install: manual\n  required: []\n")
            (root / "skills").mkdir()
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_profiles.py"), "--root", str(root)],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"- {self.REL}: the profile has a hooks/ folder, so it needs top-level `install: manual`",
                          result.stderr)
            self.assertIn(f"- {self.REL}: `skills.install`: an install key is read only at the top level",
                          result.stderr)
            self.assertIn(f"- {self.REL}:3: indented `install` line", result.stderr)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_real_email_assistant_profile_passes_the_install_checks(self):
        repo = SCRIPTS.parent
        profile = repo / "profiles" / "email-assistant"
        path = profile / "profile.yaml"
        rel = "profiles/email-assistant/profile.yaml"
        data = validate_profiles.load_yaml(path)
        self.assertTrue((profile / "hooks").is_dir())
        self.assertEqual(validate_profiles.check_install_key(data, rel), [])
        self.assertEqual(validate_profiles.check_install_lines(path.read_text(), rel), [])
        self.assertEqual(validate_profiles.check_hooks_need_manual(profile, data, rel, path.read_text()), [])


if __name__ == "__main__":
    unittest.main()
