#!/usr/bin/env python3
"""Tests for scripts/sync_org.py: `org.assign_only`, `org.handoff` and `org.exclude_from_routing`
validation and rendering, the generated outputs end to end, and the real profiles/ tree.

Run from the repo root (needs PyYAML, like sync_org.py itself):

    uv run --with pyyaml python -m unittest scripts/test_sync_org.py

Most tests build a small synthetic org in a temporary directory. `RealTreeTest` reads the
real profiles/ tree and never writes to it.
"""
from __future__ import annotations

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import yaml  # noqa: F401
except ImportError:  # pragma: no cover - sync_org.py needs PyYAML too
    yaml = None

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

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

# A router, two managers joined by a dotted line, and a contributor under each manager.
ROUTED_ORG = {
    "ceo": "  division: Executive\n  reports_to: principal\n",
    "orchestrator": "  division: Executive\n  reports_to: ceo\n  staff: true\n  routes_to_any: true\n",
    "chro": "  division: Executive\n  reports_to: ceo\n  works_with:\n    - cfo\n",
    "cfo": "  division: Executive\n  reports_to: ceo\n",
    "analyst": "  division: Executive\n  reports_to: cfo\n",
    "talent-scout": "  division: Executive\n  reports_to: chro\n",
}


class OrgCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="sync-org-test-"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write_org(self, blocks: dict[str, str], top: dict[str, str] | None = None) -> "sync_org.Org":
        """One profile per entry; `top` adds top-level profile.yaml lines (such as `install: manual`)."""
        shutil.rmtree(self.root / "profiles", ignore_errors=True)
        for name, block in blocks.items():
            d = self.root / "profiles" / name
            d.mkdir(parents=True)
            extra = (top or {}).get(name, "")
            (d / "profile.yaml").write_text(f"name: {name}\ndescription: {name} profile.\n{extra}org:\n{block}")
        return sync_org.Org(self.root)


@unittest.skipIf(yaml is None, "PyYAML not installed")
class AssignOnlyTest(OrgCase):
    def build(self, assign_only_line: str, scout_reports_to: str = "chro") -> "sync_org.Org":
        blocks = {}
        for name, block in BASE_ORG.items():
            block = block.replace("{assign_only}", assign_only_line)
            if name == "talent-scout":
                block = block.replace("reports_to: chro", "reports_to: " + scout_reports_to)
            blocks[name] = block
        return self.write_org(blocks)

    def test_reports_is_valid(self):
        org = self.build("  assign_only: reports\n")
        self.assertEqual(org.errors, [])
        self.assertEqual(org.may_assign("chro"), ["talent-scout"])

    def test_wrong_string_values_rejected(self):
        for value in ("peers", "true", "'reports '"):
            with self.subTest(value=value):
                org = self.build(f"  assign_only: {value}\n")
                self.assertIn("profiles/chro/profile.yaml: org.assign_only: must be `reports`", org.errors)

    def test_non_string_values_rejected_without_crash(self):
        # A list or mapping used to raise TypeError.
        for value in ("[reports]", "{a: b}", "1", "null"):
            with self.subTest(value=value):
                org = self.build(f"  assign_only: {value}\n")
                self.assertIn("profiles/chro/profile.yaml: org.assign_only: must be `reports`", org.errors)

    def test_needs_a_report(self):
        org = self.build("  assign_only: reports\n", scout_reports_to="ceo")
        self.assertIn("profiles/chro/profile.yaml: org.assign_only: needs at least one profile that reports to it",
                      org.errors)

    def test_agents_intro_for_assign_only(self):
        # No "hand work to" for a profile that may assign only to its reports.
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


@unittest.skipIf(yaml is None, "PyYAML not installed")
class HandoffSummaryTest(OrgCase):
    """`org.handoff: summary`: a contributor that writes no pyramid completes cards with a summary."""

    def build(self, extra: dict[str, str]) -> "sync_org.Org":
        """BASE_ORG without assign_only, plus extra org lines per profile name."""
        return self.write_org({name: block.replace("{assign_only}", "") + extra.get(name, "")
                               for name, block in BASE_ORG.items()})

    def test_accepted_for_a_contributor(self):
        org = self.build({"talent-scout": "  handoff: summary\n"})
        self.assertEqual(org.errors, [])
        self.assertFalse(org.is_manager("talent-scout"))

    def test_rejected_for_a_profile_with_reports(self):
        org = self.build({"chro": "  handoff: summary\n"})
        self.assertIn("profiles/chro/profile.yaml: org.handoff: `summary` is for contributors; "
                      "this profile has reports", org.errors)

    def test_rejected_with_routes_to_any(self):
        # routes_to_any makes a profile a manager, so the contributor-only rule refuses it.
        org = self.build({"talent-scout": "  handoff: summary\n  routes_to_any: true\n"})
        self.assertIn("profiles/talent-scout/profile.yaml: org.handoff: `summary` is for contributors; "
                      "this profile has reports", org.errors)

    def test_rejected_with_assign_only(self):
        org = self.build({"talent-scout": "  handoff: summary\n  assign_only: reports\n"})
        self.assertIn("profiles/talent-scout/profile.yaml: org.assign_only: needs at least one profile that "
                      "reports to it", org.errors)

    def test_other_values_rejected(self):
        for value in ("pyramid", "Summary", "'summary '", "true", "[summary]", "{a: b}", "1", "null"):
            with self.subTest(value=value):
                org = self.build({"talent-scout": f"  handoff: {value}\n"})
                self.assertIn("profiles/talent-scout/profile.yaml: org.handoff: the only value is `summary`",
                              org.errors)

    def test_org_position_for_summary_handoff(self):
        org = self.build({"talent-scout": "  handoff: summary\n"})
        self.assertEqual(org.errors, [])
        text = org.soul_position("talent-scout")
        self.assertTrue(text.startswith("## Org Position\n\n" + sync_org.SOUL_GENERATED + " "))
        # No pyramid and no work directory: the result goes in the completion summary.
        self.assertIn("- **Where output goes:** nowhere on disk.", text)
        self.assertIn("`handoff: summary`", text)
        self.assertNotIn("org-workdir", text)
        self.assertNotIn('\\"pyramid\\"', text)
        self.assertNotIn('"pyramid"', text)
        # The generator cannot see tool settings, so it does not claim any.
        self.assertNotIn("file tools", text)
        # It does not load org-workflow, assigns no cards and returns work to its manager.
        self.assertIn("You do not load the `org-workflow` skill", text)
        self.assertNotIn("contributor-loop", text)
        self.assertIn("- **May assign cards to:** no one", text)
        self.assertIn("- **Mode:** individual contributor.", text)
        self.assertIn("return work that is not yours to `chro`", text)
        self.assertIn("- **Reports to:** `chro`\n", text)
        self.assertIn("- **Escalation path:** `chro` → `ceo` → the human principal", text)

    def test_summary_variant_differs_only_in_three_lines(self):
        """The summary variant is the main path with the intro, output and mode lines changed."""
        plain = self.build({}).soul_position("talent-scout").splitlines()
        summary = self.build({"talent-scout": "  handoff: summary\n"}).soul_position("talent-scout").splitlines()
        self.assertEqual(len(plain), len(summary))
        changed = [a.split(":**")[0] if a.startswith("- **") else "intro"
                   for a, b in zip(plain, summary) if a != b]
        self.assertEqual(changed, ["intro", "- **Where output goes", "- **Mode"])

    def test_with_staff_keeps_the_staff_marker(self):
        org = self.build({"talent-scout": "  handoff: summary\n  staff: true\n"})
        self.assertEqual(org.errors, [])
        text = org.soul_position("talent-scout")
        self.assertIn("- **Reports to:** `chro` (staff role, not a line manager)", text)
        self.assertIn("- **Where output goes:** nowhere on disk.", text)
        # The manager lists it under Staff, marked as a summary handoff.
        self.assertIn("- **Staff:**\n  - `talent-scout`" + sync_org.SUMMARY_REPORT_MARK, org.soul_position("chro"))

    def test_with_works_with_keeps_dotted_lines(self):
        org = self.build({"talent-scout": "  handoff: summary\n  works_with:\n    - cfo\n"})
        self.assertEqual(org.errors, [])
        self.assertIn("- **Dotted lines (name them when you return work):** `cfo`", org.soul_position("talent-scout"))

    def test_with_principal_link_keeps_the_principal_line(self):
        org = self.build({"talent-scout": "  handoff: summary\n  works_with:\n    - principal\n"})
        self.assertEqual(org.errors, [])
        self.assertIn("- **Serves the human principal directly** as well as through `chro`.",
                      org.soul_position("talent-scout"))

    def test_manager_marks_the_summary_report(self):
        org = self.build({"talent-scout": "  handoff: summary\n"})
        self.assertIn("  - `talent-scout`" + sync_org.SUMMARY_REPORT_MARK + ": talent-scout profile.",
                      org.soul_position("chro"))
        self.assertNotIn(sync_org.SUMMARY_REPORT_MARK, self.build({}).soul_position("chro"))

    def test_org_position_unchanged_without_handoff(self):
        org = self.build({})
        self.assertEqual(org.errors, [])
        text = org.soul_position("talent-scout")
        self.assertIn("Load the `org-workflow` skill", text)
        self.assertIn("org-workdir", text)
        self.assertNotIn("nowhere on disk", text)

    def test_agents_position_unchanged_by_handoff(self):
        # The AGENTS.md section (for coding agents) does not depend on the key.
        self.assertEqual(self.build({}).position("talent-scout"),
                         self.build({"talent-scout": "  handoff: summary\n"}).position("talent-scout"))

    def test_yaml_record_and_how_to_use(self):
        org = self.build({"talent-scout": "  handoff: summary\n"})
        doc = yaml.safe_load(org.agents_yaml(""))
        self.assertEqual(doc["profiles"]["talent-scout"]["handoff"], "summary")
        self.assertNotIn("handoff", doc["profiles"]["cfo"])
        self.assertTrue(any("handoff: summary" in line and "no pyramid" in line for line in doc["how_to_use"]))

    def test_chart_note_states_the_exception(self):
        org = self.build({"talent-scout": "  handoff: summary\n"})
        roster = org.roster()
        self.assertIn("- **Summary handoff.** " + sync_org.HANDOFF_EXCEPTION + " Profiles: `talent-scout`.", roster)
        self.assertNotIn("Exceptions to the org rules", self.build({}).roster())


@unittest.skipIf(yaml is None, "PyYAML not installed")
class ModeLineTest(OrgCase):
    """The generated Mode line: managers split and delegate by part; the CEO delegates only."""

    def build(self) -> "sync_org.Org":
        org = self.write_org(dict(ROUTED_ORG))
        self.assertEqual(org.errors, [])
        return org

    @staticmethod
    def mode(text: str) -> str:
        lines = [line for line in text.splitlines() if line.startswith("- **Mode:**")]
        assert len(lines) == 1, lines
        return lines[0]

    def test_manager_splits_and_delegates_by_part(self):
        org = self.build()
        for name, boss in (("cfo", "ceo"), ("chro", "ceo"), ("orchestrator", "ceo")):
            with self.subTest(manager=name):
                line = self.mode(org.soul_position(name))
                self.assertTrue(line.startswith("- **Mode:** manager. Follow `org-workflow` manager-loop: "
                                                "break the request into parts;"), line)
                self.assertIn("assign each part that a profile below would solve better to that profile, as a card",
                              line)
                self.assertIn("do yourself only the parts you are best placed to do; "
                              "work no report's role covers stays with you;", line)
                self.assertTrue(line.endswith(f"Work none of them can do goes back to `{boss}`."), line)
                # The old, narrower wording is gone.
                self.assertNotIn("only your role can do", line)

    def test_ceo_delegates_only(self):
        line = self.mode(self.build().soul_position("ceo"))
        self.assertTrue(line.startswith("- **Mode:** manager, the top of the org, delegate only."), line)
        self.assertIn('its section "The CEO: delegate only": you never do the work.', line)
        self.assertIn("Your own parts are the routing decision, putting to the human principal a decision only they "
                      "can make, combining your reports' results, and the relay to the human principal.", line)
        # The CEO frames the owner's decision; it does not decide in the owner's place.
        self.assertNotIn("a decision only the human principal can make", line)
        self.assertIn("unassigned work comes to you to route", line)
        self.assertIn("never to ask which profile should take it", line)
        # The general manager text that lets a manager do a part itself is not in the CEO's line.
        self.assertNotIn("best placed to do", line)
        self.assertNotIn("stays with you", line)
        self.assertNotIn("only your role can do", line)

    def test_contributors_unchanged(self):
        org = self.build()
        for name in ("analyst", "talent-scout"):
            with self.subTest(contributor=name):
                self.assertTrue(self.mode(org.soul_position(name)).startswith(
                    "- **Mode:** individual contributor. Follow `org-workflow` contributor-loop"))


@unittest.skipIf(yaml is None, "PyYAML not installed")
class ExcludeFromRoutingTest(OrgCase):
    """`org.exclude_from_routing: true`: only the profile's manager may assign it cards."""

    def build(self, extra: dict[str, str], top: dict[str, str] | None = None) -> "sync_org.Org":
        return self.write_org({name: block + extra.get(name, "") for name, block in ROUTED_ORG.items()}, top)

    def assert_only_manager_assigns(self, org: "sync_org.Org", name: str, manager: str) -> None:
        for p in org.profiles:
            with self.subTest(assigner=p):
                if p == manager:
                    self.assertIn(name, org.may_assign(p))
                else:
                    self.assertNotIn(name, org.may_assign(p))

    def test_baseline_router_assigns_everyone(self):
        org = self.build({})
        self.assertEqual(org.errors, [])
        self.assertIn("talent-scout", org.may_assign("orchestrator"))

    def test_left_out_of_every_list_but_the_managers(self):
        org = self.build({"talent-scout": "  exclude_from_routing: true\n"})
        self.assertEqual(org.errors, [])
        self.assertNotIn("talent-scout", org.may_assign("orchestrator"))
        self.assertIn("analyst", org.may_assign("orchestrator"))
        # chro's own list (direct reports first) and its dotted-line peer cfo's list.
        self.assertEqual(org.may_assign("chro")[0], "talent-scout")
        self.assertNotIn("talent-scout", org.may_assign("cfo"))
        self.assert_only_manager_assigns(org, "talent-scout", "chro")

    def test_router_text_names_the_exclusion(self):
        org = self.build({"talent-scout": "  exclude_from_routing: true\n"})
        line = next(l for l in org.soul_position("orchestrator").splitlines() if "May assign cards to" in l)
        self.assertIn("any profile except `ceo` and the profiles only their manager routes work to (`talent-scout`):",
                      line)
        self.assertNotIn("`talent-scout`", line.split("routes work to (`talent-scout`):", 1)[1])
        self.assertIn("`talent-scout`", org.soul_position("chro"))
        plain = self.build({})
        self.assertIn("- **May assign cards to:** any profile except `ceo`: ", plain.soul_position("orchestrator"))

    def test_false_is_accepted_and_changes_nothing(self):
        org = self.build({"talent-scout": "  exclude_from_routing: false\n"})
        self.assertEqual(org.errors, [])
        self.assertIn("talent-scout", org.may_assign("orchestrator"))

    def test_non_boolean_values_rejected(self):
        for value in ("'true'", "1", "0", "null", "[true]", "{a: b}", "manual", "'yes'"):
            with self.subTest(value=value):
                org = self.build({"talent-scout": f"  exclude_from_routing: {value}\n"})
                self.assertIn("profiles/talent-scout/profile.yaml: org.exclude_from_routing: must be true or false",
                              org.errors)

    def test_with_handoff_summary(self):
        org = self.build({"talent-scout": "  exclude_from_routing: true\n  handoff: summary\n"})
        self.assertEqual(org.errors, [])
        self.assert_only_manager_assigns(org, "talent-scout", "chro")
        self.assertIn("- **Where output goes:** nowhere on disk.", org.soul_position("talent-scout"))
        rec = yaml.safe_load(org.agents_yaml(""))["profiles"]["talent-scout"]
        self.assertEqual((rec["handoff"], rec["exclude_from_routing"]), ("summary", True))

    def test_with_install_manual(self):
        # `install: manual` is a top-level key for the installer; the org keys are unaffected by it.
        org = self.build({"talent-scout": "  exclude_from_routing: true\n  handoff: summary\n"},
                         top={"talent-scout": "install: manual\n"})
        self.assertEqual(org.errors, [])
        self.assert_only_manager_assigns(org, "talent-scout", "chro")

    def test_rejected_combinations(self):
        cases = {
            "staff": ({"talent-scout": "  exclude_from_routing: true\n  staff: true\n"},
                      "profiles/talent-scout/profile.yaml: org.exclude_from_routing: cannot be combined with `staff`"),
            "routes_to_any": ({"talent-scout": "  exclude_from_routing: true\n  routes_to_any: true\n"},
                              "profiles/talent-scout/profile.yaml: org.exclude_from_routing: cannot be combined "
                              "with `routes_to_any`"),
            "works_with": ({"talent-scout": "  exclude_from_routing: true\n  works_with:\n    - cfo\n"},
                           "profiles/talent-scout/profile.yaml: org.exclude_from_routing: cannot be combined "
                           "with `works_with`"),
            "incoming works_with": ({"talent-scout": "  exclude_from_routing: true\n",
                                     "analyst": "  works_with:\n    - talent-scout\n"},
                                    "profiles/analyst/profile.yaml: org.works_with[0].to: `talent-scout` has "
                                    "exclude_from_routing; only its manager routes work to it, so it takes no "
                                    "dotted lines"),
            "manager with a dotted line": ({"chro": "  exclude_from_routing: true\n"},
                        "profiles/chro/profile.yaml: org.exclude_from_routing: cannot be combined with `works_with`"),
        }
        for label, (extra, message) in cases.items():
            with self.subTest(label):
                self.assertIn(message, self.build(extra).errors)

    def test_rejected_on_a_profile_with_reports(self):
        org = self.write_org({**ROUTED_ORG, "talent-scout": ROUTED_ORG["talent-scout"] + "  exclude_from_routing: true\n",
                              "intern": "  division: Executive\n  reports_to: talent-scout\n"})
        self.assertIn("profiles/talent-scout/profile.yaml: org.exclude_from_routing: is for contributors; this "
                      "profile has reports", org.errors)

    def test_yaml_and_chart_note(self):
        org = self.build({"talent-scout": "  exclude_from_routing: true\n"})
        doc = yaml.safe_load(org.agents_yaml(""))
        self.assertIs(doc["profiles"]["talent-scout"]["exclude_from_routing"], True)
        self.assertNotIn("exclude_from_routing", doc["profiles"]["analyst"])
        self.assertNotIn("talent-scout", doc["profiles"]["orchestrator"]["may_assign_to"])
        self.assertIn("talent-scout", doc["profiles"]["chro"]["may_assign_to"])
        self.assertTrue(any("exclude_from_routing" in line for line in doc["how_to_use"]))
        self.assertIn("- **Excluded from routing.** " + sync_org.EXCLUDE_NOTE
                      + " Profiles: `talent-scout` (manager: `chro`).", org.roster())


@unittest.skipIf(yaml is None, "PyYAML not installed")
class OutputsTest(OrgCase):
    """outputs() end to end on a synthetic tree, and the chart file name held in one place."""

    CHART = ("# Org chart\n\n" + "".join(f"<!-- BEGIN GENERATED: {r} -->\n<!-- END GENERATED: {r} -->\n\n"
                                         for r in ("overview", "full", "divisions", "roster"))
             + "## Where to start\n\n| You want to… | Start with |\n|---|---|\n| hire | chro |\n")

    def build_files(self, extra: dict[str, str], skip: tuple[str, ...] = ()) -> "sync_org.Org":
        org = self.write_org({name: block.replace("{assign_only}", "") + extra.get(name, "")
                              for name, block in BASE_ORG.items()})
        for name in BASE_ORG:
            for f in ("SOUL.md", "AGENTS.md"):
                if f"{name}/{f}" not in skip:
                    (self.root / "profiles" / name / f).write_text(f"# {name}\n\nBody.\n")
        (self.root / sync_org.CHART_FILE).write_text(self.CHART)
        (self.root / "scripts").mkdir(exist_ok=True)
        return org

    def test_summary_profile_end_to_end(self):
        org = self.build_files({"talent-scout": "  handoff: summary\n"})
        self.assertEqual(org.errors, [])
        files = sync_org.outputs(org)
        soul = files[self.root / "profiles" / "talent-scout" / "SOUL.md"]
        self.assertIn("<!-- BEGIN GENERATED: org-position -->\n\n" + org.soul_position("talent-scout"), soul)
        agents = files[self.root / "profiles" / "talent-scout" / "AGENTS.md"]
        self.assertTrue(agents.endswith("\n\n" + org.position("talent-scout")))
        doc = yaml.safe_load(files[self.root / sync_org.CHART_YAML])
        self.assertEqual(doc["profiles"]["talent-scout"]["handoff"], "summary")
        self.assertEqual(doc["entry_points"], [{"when": "hire", "start_with": ["chro"]}])
        self.assertIn("Exceptions to the org rules", files[self.root / sync_org.CHART_FILE])

    def test_missing_files_are_reported_not_raised(self):
        self.build_files({}, skip=("talent-scout/AGENTS.md",))
        problems = sync_org.check(self.root)
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0].startswith("profiles/talent-scout/AGENTS.md: missing"))

    def test_check_passes_after_writing(self):
        org = self.build_files({"talent-scout": "  handoff: summary\n  exclude_from_routing: true\n"})
        for path, text in sync_org.outputs(org).items():
            path.write_text(text)
        self.assertEqual(sync_org.check(self.root), [])

    def test_chart_file_name_written_once(self):
        # Counted by the constants' values, so renaming a chart file means changing one constant.
        source = (SCRIPTS / "sync_org.py").read_text()
        self.assertEqual(source.count(f'"{sync_org.CHART_FILE}"'), 1)
        self.assertEqual(source.count(f'"{sync_org.CHART_YAML}"'), 1)
        # Outside the docstring, the names appear only in the two constants.
        code = source.split('"""', 2)[2]
        names = "|".join(re.escape(n) for n in (sync_org.CHART_FILE, sync_org.CHART_YAML))
        self.assertEqual(len(re.findall(names, code)), 2)


@unittest.skipIf(yaml is None, "PyYAML not installed")
class RealTreeTest(unittest.TestCase):
    """The real profiles/ tree: read only."""

    @classmethod
    def setUpClass(cls):
        cls.org = sync_org.Org(REPO)

    def test_org_blocks_are_valid(self):
        self.assertEqual(self.org.errors, [])

    def test_email_assistant_routing(self):
        org = self.org
        if "email-assistant" not in org.profiles:
            self.skipTest("no email-assistant profile in this tree")
        o = org.data["email-assistant"]
        self.assertEqual(o.get("handoff"), "summary")
        self.assertIs(o.get("exclude_from_routing"), True)
        manager = o["reports_to"]
        self.assertIn("email-assistant", org.may_assign(manager))
        for p in org.profiles:
            if p != manager:
                with self.subTest(assigner=p):
                    self.assertNotIn("email-assistant", org.may_assign(p))
        routers = [p for p in org.profiles if org.data[p].get("routes_to_any")]
        self.assertTrue(routers)
        for r in routers:
            excluded = sorted(p for p in org.profiles if org.data[p].get("exclude_from_routing") is True)
            self.assertIn("email-assistant", excluded)
            listed = ", ".join("`%s`" % p for p in excluded)
            self.assertIn("the profiles only their manager routes work to (%s)" % listed, org.soul_position(r))
        chart = (REPO / sync_org.CHART_FILE).read_text()
        rec = yaml.safe_load(org.agents_yaml(chart))["profiles"]["email-assistant"]
        self.assertEqual((rec["handoff"], rec["exclude_from_routing"]), ("summary", True))

    def test_n8n_operator_routing(self):
        """n8n-operator holds an admin-account key: only its manager may assign it cards."""
        org = self.org
        if "n8n-operator" not in org.profiles:
            self.skipTest("no n8n-operator profile in this tree")
        o = org.data["n8n-operator"]
        self.assertIs(o.get("exclude_from_routing"), True)
        self.assertEqual(o["reports_to"], "automation-manager")
        self.assertFalse(o.get("works_with"))
        self.assertIn("n8n-operator", org.may_assign("automation-manager"))
        for p in org.profiles:
            if p != "automation-manager":
                with self.subTest(assigner=p):
                    self.assertNotIn("n8n-operator", org.may_assign(p))
        routers = [p for p in org.profiles if org.data[p].get("routes_to_any")]
        self.assertTrue(routers)
        for r in routers:
            self.assertRegex(org.soul_position(r), r"the profiles only their manager routes work to \([^)]*`n8n-operator`")
        chart = (REPO / sync_org.CHART_FILE).read_text()
        rec = yaml.safe_load(org.agents_yaml(chart))["profiles"]["n8n-operator"]
        self.assertIs(rec["exclude_from_routing"], True)

    def test_division_members_match_their_records(self):
        """Every profile listed under a `divisions:` entry carries that division in its own record."""
        doc = yaml.safe_load(self.org.agents_yaml((REPO / sync_org.CHART_FILE).read_text()))
        for div in doc["divisions"]:
            for m in div.get("members", []) + [x for t in div.get("teams", []) for x in t["members"]]:
                self.assertEqual(doc["profiles"][m]["division"], div["name"], m)

    def test_keys_change_only_the_profile_its_manager_and_routers(self):
        """With `handoff` and `exclude_from_routing` removed, every other profile renders identically.

        Compares the generated text, not the committed files: a branch may carry org edits that are
        regenerated only at install, and `sync_org.py --check` covers the files.
        """
        keyed = {p for p, o in self.org.data.items() if "handoff" in o or "exclude_from_routing" in o}
        if not keyed:
            self.skipTest("no profile in this tree uses the keys")
        plain = sync_org.Org.__new__(sync_org.Org)
        plain.__dict__.update(self.org.__dict__)
        plain.data = {p: {k: v for k, v in o.items() if k not in ("handoff", "exclude_from_routing")}
                      for p, o in self.org.data.items()}
        allowed = set(keyed) | {self.org.data[p]["reports_to"] for p in keyed}
        allowed |= {p for p in self.org.profiles if self.org.data[p].get("routes_to_any")}
        changed = {p for p in self.org.profiles
                   if self.org.soul_position(p) != plain.soul_position(p) or self.org.position(p) != plain.position(p)
                   or self.org.may_assign(p) != plain.may_assign(p)}
        self.assertLessEqual(changed, allowed)
        self.assertEqual({p for p in self.org.profiles if self.org.position(p) != plain.position(p)}, set())


if __name__ == "__main__":
    unittest.main()
