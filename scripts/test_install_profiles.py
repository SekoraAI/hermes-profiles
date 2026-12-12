#!/usr/bin/env python3
"""Tests for scripts/install_profiles.sh: the `install: manual` key.

Runs the real script with `sh` against a throwaway repo and a stub `hermes` command
(HERMES_BIN), so no Hermes instance is touched. Covers the forms of the key the script
must accept (quotes, comments, CRLF), the forms it must refuse (it fails closed: exit 2,
nothing changed), the "manual: not managed" lines of list/install/update/org-setup/check,
and the read-only comparison of a hand-installed SOUL.md with the repo's, outside the body of
its "Voice rules" section.

Run from the repo root (standard library only):

    python3 scripts/test_install_profiles.py
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "install_profiles.sh"
# The shell to run it with; CI's `sh` is dash. Set INSTALL_TEST_SH=dash (or bash) to try another.
SH = os.environ.get("INSTALL_TEST_SH", "sh")

REGION = ("<!-- BEGIN GENERATED: org-position -->\n\n## Org Position\n\n- **Reports to:** `alpha`\n\n"
          "<!-- END GENERATED: org-position -->\n")
VOICE_PLACEHOLDER = "The owner adds the principal's voice rules here, in the installed copy.\n"
# The repo's SOUL.md of the hand-installed test profile; check compares all of it except the
# body of the "Voice rules" section.
MAIL_SOUL = ("# Mail\n\n## Hard rules\n\n1. Never send.\n2. Drafts only.\n\n## How I write\n\n- Plain words.\n\n"
             "### Voice rules\n\n" + VOICE_PLACEHOLDER + "\n## The guardrail behind these rules\n\nOne layer of several.\n\n"
             + REGION)
VOICE_FILLED = "- Name: Example Principal\n- Sign-off: Best\n- Avoid: synergy\n"

# A stub `hermes`: profiles are directories under $STUB_HOME; `config get KEY` prints the file
# $STUB_HOME/<profile>/<KEY> when it exists; every other call is logged and succeeds.
STUB = r"""#!/bin/sh
home="$STUB_HOME"
name=default
if [ "$1" = "-p" ]; then name=$2; shift 2; fi
echo "$name $*" >> "$home/calls.log"
case "$*" in
  *--help*) echo "--no-credentials --no-skills --no-alias"; exit 0 ;;
esac
case "$1 $2" in
  "config path") [ -d "$home/$name" ] || exit 1; echo "$home/$name/config.yaml"; exit 0 ;;
  "config get") [ -f "$home/$name/$3" ] || exit 1; cat "$home/$name/$3"; exit 0 ;;
esac
exit 0
"""

READ_ONLY_CALLS = ("config path", "config get", "tools list", "profile create --help")


class InstallManualTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="install-profiles-test-"))
        self.repo = self.tmp / "repo"
        self.home = self.tmp / "home"
        (self.repo / "scripts").mkdir(parents=True)
        shutil.copy(SCRIPT, self.repo / "scripts" / "install_profiles.sh")
        (self.repo / "scripts" / "org-managers.txt").write_text("# generated\n")
        for plugin in ("org-human-channels", "org-handoff-check", "org-memory"):
            d = self.repo / "plugins" / plugin
            d.mkdir(parents=True)
            (d / "plugin.yaml").write_text(f"name: {plugin}\n")
            (d / "__init__.py").write_text("")
        self.profile("alpha", "")
        self.profile("mail", "install: manual\n", soul=MAIL_SOUL)
        # The default profile, with the org settings check_org reads and the dispatcher plugin.
        self.install("default")
        for key, value in (("kanban.auto_decompose", "false"), ("kanban.default_assignee", "ceo"),
                           ("plugins.enabled", "org-human-channels")):
            (self.home / "default" / key).write_text(value + "\n")
        plugin_dest = self.home / "default" / "plugins" / "org-human-channels"
        plugin_dest.mkdir(parents=True)
        for f in ("plugin.yaml", "__init__.py"):
            shutil.copy(self.repo / "plugins" / "org-human-channels" / f, plugin_dest / f)
        stub = self.tmp / "hermes"
        stub.write_text(STUB)
        stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
        self.env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HERMES_BIN": str(stub),
                    "STUB_HOME": str(self.home)}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def profile(self, name: str, top: str, soul: str = "# Soul\n", newline: str = "\n") -> None:
        d = self.repo / "profiles" / name
        d.mkdir(parents=True, exist_ok=True)
        text = f"description: {name}\n{top}skills:\n  required: []\norg:\n  division: X\n  reports_to: ceo\n"
        (d / "profile.yaml").write_bytes(text.replace("\n", newline).encode())
        (d / "SOUL.md").write_text(soul)

    def install(self, name: str, soul: str | None = None) -> Path:
        d = self.home / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "config.yaml").write_text("")
        if soul is not None:
            (d / "SOUL.md").write_text(soul)
        return d

    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        log = self.home / "calls.log"
        if log.exists():
            log.unlink()
        return subprocess.run([SH, str(self.repo / "scripts" / "install_profiles.sh"), *args],
                              capture_output=True, text=True, env=self.env, check=False)

    def write_calls(self) -> list[str]:
        """Stub calls that could change something (anything but the read-only queries)."""
        log = self.home / "calls.log"
        lines = log.read_text().splitlines() if log.exists() else []
        return [line for line in lines if not any(f" {c}" in f" {line.split(' ', 1)[1]}" for c in READ_ONLY_CALLS)]

    # ------------------------------------------------------------ accepted forms

    def test_list_prints_a_manual_line(self):
        r = self.run_script("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not installed  alpha", r.stdout)
        self.assertIn("manual: not managed  mail  not installed (set up by hand: profiles/mail/README.md)", r.stdout)
        self.assertNotIn("not installed  mail\n", r.stdout)

    def test_tolerant_forms_are_manual(self):
        forms = {
            "double quotes": ('install: "manual"\n', "\n"),
            "single quotes": ("install: 'manual'\n", "\n"),
            "comment": ("install: manual   # set up by hand\n", "\n"),
            "tab and comment": ("install:\tmanual\t# why\n", "\n"),
            "space before colon": ("install : manual\n", "\n"),
            "CRLF file": ("install: manual\n", "\r\n"),
            "quoted key": ('"install": manual\n', "\n"),
        }
        for label, (top, newline) in forms.items():
            with self.subTest(label):
                self.profile("mail", top, soul="# Mail\n\n" + REGION, newline=newline)
                r = self.run_script("list")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("manual: not managed  mail", r.stdout)

    def test_indented_install_text_is_not_the_key(self):
        # A nested key or folded text that says "install: x" is not the top-level key.
        self.profile("alpha", "notes: >-\n  install: whatever\n")
        r = self.run_script("list")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not installed  alpha", r.stdout)

    # ------------------------------------------------------------ fails closed

    def test_miswritten_values_and_keys_fail_closed(self):
        bad = {
            "capital value": "install: Manual\n",
            "typo value": "install: manul\n",
            "empty value": "install:\n",
            "comment only": "install: # manual\n",
            "no space before #": "install: manual#x\n",
            "space inside quotes": 'install: "manual "\n',
            "boolean": "install: true\n",
            "capital key": "Install: manual\n",
            "misspelled key": "instal: manual\n",
            "longer key": "installation: manual\n",
            "two lines": "install: manual\ninstall: manual\n",
            "block value": "install:\n  manual\n",
        }
        for label, top in bad.items():
            for command in (("list",), ("install", "--dry-run", "--no-model"), ("update",), ("check",),
                            ("org-setup", "--dry-run")):
                with self.subTest(label, command=command[0]):
                    self.profile("mail", top)
                    r = self.run_script(*command)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertIn("error: profiles/mail/profile.yaml: install must be 'manual' or left out", r.stderr)
                    self.assertIn("nothing was changed", r.stderr)
                    self.assertEqual(self.write_calls(), [])

    def test_missing_profile_yaml_fails_closed(self):
        (self.repo / "profiles" / "mail" / "profile.yaml").unlink()
        r = self.run_script("list")
        self.assertEqual(r.returncode, 2)
        self.assertIn("profiles/mail/profile.yaml: install must be 'manual' or left out (no profile.yaml)", r.stderr)

    def test_only_naming_a_manual_profile_refuses_writes(self):
        for command in ("install", "update", "org-setup"):
            with self.subTest(command):
                r = self.run_script(command, "--only", "alpha mail")
                self.assertEqual(r.returncode, 2)
                self.assertIn("mail is installed by hand (install: manual)", r.stderr)
                self.assertEqual(self.write_calls(), [])

    # ------------------------------------------------------------ never touched

    def test_install_and_update_leave_it_alone(self):
        self.install("alpha", soul="old\n")
        mail = self.install("mail", soul="hand-installed\n")
        r = self.run_script("update")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("updated: alpha", r.stdout)
        self.assertIn("manual: not managed  mail (update its SOUL.md by hand: profiles/mail/README.md)", r.stdout)
        self.assertEqual((mail / "SOUL.md").read_text(), "hand-installed\n")
        self.assertEqual((self.home / "alpha" / "SOUL.md").read_text(), "# Soul\n")
        r = self.run_script("install", "--no-model", "--no-org-setup")
        self.assertIn("manual: not managed  mail (install it by hand: profiles/mail/README.md)", r.stdout)
        self.assertFalse(any("mail" in line for line in self.write_calls()))

    def test_org_setup_leaves_it_alone(self):
        self.install("mail", soul="hand-installed\n")
        r = self.run_script("org-setup", "--dry-run")
        self.assertIn("manual: not managed  mail (set it up by hand: profiles/mail/README.md)", r.stdout)
        self.assertNotIn("mail/plugins", r.stdout)
        self.assertFalse((self.home / "mail" / "org-workdir").exists())

    # ------------------------------------------------------------ check: read-only compare outside Voice rules

    def assertCheckDiffers(self, r: subprocess.CompletedProcess) -> None:
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("SOUL.md differs from the repo outside the Voice rules section, or is missing: mail", r.stdout)
        self.assertEqual(self.write_calls(), [])

    def test_check_matching_soul_with_voice_rules_filled_in(self):
        for installed in (MAIL_SOUL, MAIL_SOUL.replace(VOICE_PLACEHOLDER, VOICE_FILLED),
                          MAIL_SOUL.replace(VOICE_PLACEHOLDER, VOICE_FILLED + "\n#### Words to avoid\n\n- leverage\n")):
            with self.subTest(installed=installed):
                self.install("mail", soul=installed)
                r = self.run_script("check", "--only", "mail")
                self.assertIn("manual: not managed  mail (installed by hand; checking its SOUL.md outside the "
                              "Voice rules section)", r.stdout)
                self.assertIn("SOUL.md matches the repo outside the Voice rules section: mail", r.stdout)
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertEqual(self.write_calls(), [])

    def test_check_out_of_date_hard_rules_is_a_problem(self):
        self.install("mail", soul=MAIL_SOUL.replace("2. Drafts only.\n", "").replace(VOICE_PLACEHOLDER, VOICE_FILLED))
        r = self.run_script("check", "--only", "mail")
        self.assertCheckDiffers(r)
        self.assertIn("check finished: 0 profiles checked, 1 problems", r.stdout)

    def test_check_other_differences_outside_voice_rules_are_problems(self):
        cases = {
            "title": MAIL_SOUL.replace("# Mail\n", "# Mail, edited on the instance\n"),
            "after the voice rules": MAIL_SOUL.replace("One layer of several.", "The only layer."),
            "voice rules heading removed": MAIL_SOUL.replace("### Voice rules\n\n", ""),
            "voice rules heading renamed": MAIL_SOUL.replace("### Voice rules", "### Voice"),
            "a level-3 heading added inside": MAIL_SOUL.replace(VOICE_PLACEHOLDER, "### Sign-off\n\nBest\n"),
            "org position stale": MAIL_SOUL.replace("`alpha`", "`someone-else`"),
            "org position missing": MAIL_SOUL.replace(REGION, ""),
            "trailing text": MAIL_SOUL + "\nExtra rule.\n",
        }
        for label, installed in cases.items():
            with self.subTest(label):
                self.install("mail", soul=installed)
                self.assertCheckDiffers(self.run_script("check", "--only", "mail"))

    def test_check_missing_soul_is_a_problem(self):
        d = self.install("mail")
        (d / "SOUL.md").unlink(missing_ok=True)
        self.assertCheckDiffers(self.run_script("check", "--only", "mail"))

    def test_check_repo_soul_without_region_is_a_problem(self):
        self.install("mail", soul=MAIL_SOUL)
        (self.repo / "profiles" / "mail" / "SOUL.md").write_text(MAIL_SOUL.replace(REGION, ""))
        r = self.run_script("check", "--only", "mail")
        self.assertEqual(r.returncode, 1)
        self.assertIn("the repo's SOUL.md for mail has no generated org-position region", r.stdout)

    def test_check_with_only_drafts_in_the_repo(self):
        self.install("mail", soul=MAIL_SOUL)
        (self.repo / "profiles" / "mail" / "SOUL.md").unlink()
        r = self.run_script("check", "--only", "mail")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no SOUL.md in this repo to compare for mail (its drafts are not installed yet)", r.stdout)

    def test_check_not_installed_is_not_a_problem(self):
        r = self.run_script("check", "--only", "mail")
        self.assertIn("not installed: mail (not counted as a problem)", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
