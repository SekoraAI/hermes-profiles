#!/usr/bin/env python3
"""Tests for plugins/org-handoff-check: the handoff gate on `kanban_complete`, with the focus on
what the gateway uploads to people (the plain-text brief instead of the canonical index).

The canonical pyramid keeps its local Markdown links (a relative link inside the pyramid, an
absolute link to another profile's pyramid, both in a work directory whose path has spaces, as on
a synced drive). Those links open "Not Found" when the gateway uploads the index to Slack, so the
gate refuses the index as an attachment and requires `00-brief.txt`, which has no clickable local
link.

Standard library only, as in CI. With HERMES_AGENT_DIR set to a Hermes checkout, one more test
runs the gateway's own path extraction against the summaries and the brief.

    python3 scripts/test_org_handoff_check.py
    HERMES_AGENT_DIR=/path/to/hermes-agent python3 scripts/test_org_handoff_check.py
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent / "plugins" / "org-handoff-check" / "__init__.py"
AGENT_DIR = os.environ.get("HERMES_AGENT_DIR", "").strip()

spec = importlib.util.spec_from_file_location("org_handoff_check", PLUGIN)
assert spec is not None and spec.loader is not None
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

ROOT, TASK, PEER = "t_root0001", "t_card0001", "t_peer0001"
PR_URL = "https://github.com/ExampleOrg/example-repo/pull/7"

# The index line that broke in Slack, verbatim in shape: a relative link in angle brackets.
RELATIVE_LINE = "- [Result and decisions](<01-summary/thread-scope-result.md>) -> answer and decisions\n"

GOOD_BRIEF = """Thread scope: keep a chat thread to its own work

Result: the rule and the claim-time safeguard are ready for review.
Decisions: one card per thread goal; other requests start their own root card.

Pull request (draft): {pr}
Local path (on the Hermes host, not a link): {index}
Local path (on the Hermes host, not a link): {peer}
"""


class Pyramid:
    """A work directory with one card's pyramid and a peer pyramid it links to by absolute path."""

    def __init__(self, base: Path, spaced: bool = True):
        self.work = base / ("Shared drives" if spaced else "shared") / ("Sekora Working" if spaced else "working")
        self.dir = self.work / ROOT / TASK
        self.peer_index = self.work / ROOT / PEER / "00-index.md"
        (self.dir / "01-summary").mkdir(parents=True)
        self.peer_index.parent.mkdir(parents=True)
        self.peer_index.write_text("# Peer\n")
        (self.dir / "01-summary" / "thread-scope-result.md").write_text(
            "# Result\n\nSee [the rule](<../02-analysis/rule.md>).\n")
        (self.dir / "02-analysis").mkdir()
        (self.dir / "02-analysis" / "rule.md").write_text("# Rule\n")
        self.index = self.dir / "00-index.md"
        self.index.write_text("# Thread scope\n\n" + RELATIVE_LINE
                              + f"- [Peer pyramid](<{self.peer_index}>) -> absolute cross-pyramid link\n")
        self.brief = self.dir / "00-brief.txt"
        self.write_brief(GOOD_BRIEF.format(pr=PR_URL, index=self.index, peer=self.peer_index))

    def write_brief(self, text: str) -> None:
        self.brief.write_text(text, encoding="utf-8")

    def args(self, artifacts=None, status="done", summary=None, **meta) -> dict:
        metadata = {"status": status, "pyramid": str(self.index), "pr_url": PR_URL, **meta}
        return {"summary": summary if summary is not None else f"{PR_URL} Done. Pyramid: {self.index}",
                "metadata": metadata,
                "artifacts": [str(self.brief)] if artifacts is None else artifacts}


class Base(unittest.TestCase):
    spaced = True

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="org-handoff-check-"))
        self.p = Pyramid(self.tmp, spaced=self.spaced)
        check._refusals.clear()
        check._created.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def problems(self, args: dict) -> list[str]:
        return check.problems(args, TASK, self.p.work)

    def assertRefused(self, args: dict, *needles: str) -> str:
        found = self.problems(args)
        self.assertTrue(found, "expected a refusal")
        text = "\n".join(found)
        for needle in needles:
            self.assertIn(needle, text)
        return text


class CanonicalPyramidStaysLocal(Base):
    def test_relative_and_absolute_local_links_stay_in_the_index_and_pass(self):
        # The canonical index keeps both kinds of local link, and they resolve on disk.
        text = self.p.index.read_text()
        self.assertIn("(<01-summary/thread-scope-result.md>)", text)
        self.assertIn(f"(<{self.p.peer_index}>)", text)
        self.assertEqual(len(check.local_links(text)), 2)
        self.assertEqual(check.broken_links(self.p.dir), [])
        # The handoff (index in metadata.pyramid, brief attached) passes.
        self.assertEqual(self.problems(self.p.args()), [])

    def test_uploaded_files_have_no_clickable_local_link(self):
        args = self.p.args()
        uploads = check._artifact_paths(args, args["metadata"])
        self.assertEqual(uploads, [str(self.p.brief)])
        for path in uploads:
            self.assertFalse(path.endswith(".md"))
            body = Path(path).read_text()
            self.assertEqual(check.local_links(body), [])
            self.assertIsNone(check.MD_LINK_SYNTAX.search(body))
            self.assertIsNone(check.ANGLE_LINK_SYNTAX.search(body))
        # The brief still names the local paths, as labelled text.
        self.assertIn(f"Local path (on the Hermes host, not a link): {self.p.index}", self.p.brief.read_text())


class IndexAttachmentRefused(Base):
    def test_the_slack_failure_index_with_relative_link_is_refused(self):
        self.assertRefused(self.p.args(artifacts=[str(self.p.index), str(self.p.brief)]),
                           "00-index.md", "is a pyramid index", "attach 00-brief.txt instead")

    def test_index_alone_is_refused_and_brief_required(self):
        text = self.assertRefused(self.p.args(artifacts=[str(self.p.index)]), "is a pyramid index")
        self.assertIn(f"artifacts must include {self.p.brief}", text)

    def test_index_passed_in_metadata_artifacts_is_refused(self):
        args = self.p.args()
        args["metadata"]["artifacts"] = [str(self.p.index)]
        self.assertRefused(args, "is a pyramid index")

    def test_another_pyramids_index_is_refused(self):
        self.assertRefused(self.p.args(artifacts=[str(self.p.peer_index), str(self.p.brief)]),
                           "is a pyramid index")

    def test_markdown_with_local_links_is_refused(self):
        l1 = self.p.dir / "01-summary" / "thread-scope-result.md"
        self.assertRefused(self.p.args(artifacts=[str(l1), str(self.p.brief)]), "Markdown with local links")

    def test_other_deliverables_stay_attached(self):
        csv = self.p.dir / "03-data.csv"
        csv.write_text("a,b\n1,2\n")
        web_md = self.p.dir / "notes.md"
        web_md.write_text("# Notes\n\nSee [the PR](https://github.com/ExampleOrg/example-repo/pull/7).\n")
        self.assertEqual(self.problems(self.p.args(artifacts=[str(self.p.brief), str(csv), str(web_md)])), [])

    def test_returned_needs_no_brief_but_may_not_attach_the_index(self):
        args = self.p.args(artifacts=[], status="returned", needs="blocked on access")
        self.assertEqual(self.problems(args), [])
        args = self.p.args(artifacts=[str(self.p.index)], status="returned", needs="blocked on access")
        self.assertRefused(args, "is a pyramid index")


class BriefRequiredAndSafe(Base):
    def test_missing_brief_attachment(self):
        self.assertRefused(self.p.args(artifacts=[]), "artifacts must include", "00-brief.txt")

    def test_brief_attached_but_not_written(self):
        self.p.brief.unlink()
        self.assertRefused(self.p.args(), "does not exist")

    def test_empty_brief(self):
        self.p.write_brief("  \n")
        self.assertRefused(self.p.args(), "is empty")

    def test_brief_not_utf8(self):
        self.p.brief.write_bytes(b"\xff\xfe\x00bad")
        self.assertRefused(self.p.args(), "cannot be read as UTF-8")

    def brief_refused(self, line: str, *needles: str) -> None:
        self.p.write_brief("Result: done.\n" + line + "\n")
        self.assertRefused(self.p.args(), *needles)

    def test_brief_with_the_relative_markdown_link(self):
        self.brief_refused(RELATIVE_LINE, "uses link syntax")

    def test_brief_with_an_absolute_markdown_link(self):
        self.brief_refused(f"- [Peer](<{self.p.peer_index}>)", "uses link syntax")

    def test_brief_with_a_bare_absolute_markdown_link(self):
        self.brief_refused("- [Peer](/tmp/peer/00-index.md)", "uses link syntax")

    def test_brief_with_slack_angle_link(self):
        self.brief_refused(f"<{PR_URL}|the PR>", "uses link syntax")

    def test_brief_with_file_uri(self):
        self.brief_refused("Local path (on the Hermes host, not a link): file:///tmp/x.md", "file: URI")

    def test_brief_with_unlabelled_local_path(self):
        self.brief_refused(f"Index: {self.p.index}", "local paths a reader may take for links")

    def test_brief_with_unlabelled_home_path(self):
        self.brief_refused("See ~/notes/x.txt", "local paths a reader may take for links")

    def test_brief_with_unapproved_urls(self):
        for url in ("https://files.example-drive.test/d/abc/view", "http://github.com/ExampleOrg/x",
                    "http://localhost:8080/x", "https://127.0.0.1/x", "https://github.com.evil.example/x",
                    "https://github.com@evil.example/x", "ftp://github.com/x"):
            with self.subTest(url=url):
                self.brief_refused(f"Link: {url}", "a brief may link only to")

    def test_brief_with_approved_urls(self):
        for url in (PR_URL, PR_URL + "/", "https://github.com/ExampleOrg/example-repo/compare/main...b",
                    "https://gitlab.com/group/project/-/merge_requests/3"):
            with self.subTest(url=url):
                self.p.write_brief(f"Result: done.\nLink: {url}.\n")
                self.assertEqual(self.problems(self.p.args()), [])

    def test_pr_url_on_another_host_is_approved_only_when_it_is_the_cards_pr(self):
        own = "https://git.example.com/group/project/-/merge_requests/3"
        self.p.write_brief(f"Merge request: {own}\n")
        self.assertEqual(self.problems(self.p.args(pr_url=own)), [])
        self.assertRefused(self.p.args(), "a brief may link only to")

    def test_plain_prose_with_slashes_is_fine(self):
        self.p.write_brief("Result: and/or 1/2 done; see scripts/test_org_handoff_check.py in the PR.\n")
        self.assertEqual(self.problems(self.p.args()), [])


class SummaryPathUpload(Base):
    """The gateway uploads every existing file whose bare path (no spaces) is in the summary."""
    spaced = False

    def test_bare_pyramid_path_without_spaces_is_refused(self):
        self.assertRefused(self.p.args(), "as a bare path", "backticks")

    def test_backticked_pyramid_path_passes(self):
        self.assertEqual(self.problems(self.p.args(summary=f"{PR_URL} Done. Pyramid: `{self.p.index}`")), [])

    def test_legacy_result_field_is_checked_too(self):
        args = self.p.args(summary=f"Done. Pyramid: `{self.p.index}`")
        args["result"] = f"see {self.p.index}"
        self.assertRefused(args, "result names")


class SpacedSummaryPath(Base):
    def test_spaced_path_is_not_an_upload(self):
        # A path with spaces is not picked up by the gateway, so it is not refused.
        self.assertEqual(check.summary_uploads(f"Pyramid: {self.p.index}"), [])


class HookEndToEnd(Base):
    def run_hook(self, args: dict):
        with mock.patch.dict(os.environ, {"HERMES_KANBAN_TASK": TASK}), \
                mock.patch.object(check, "_work_cache", self.p.work):
            return check.on_pre_tool_call(tool_name="kanban_complete", args=args)

    def test_index_attachment_blocks_the_call(self):
        res = self.run_hook(self.p.args(artifacts=[str(self.p.index)]))
        self.assertEqual(res["action"], "block")
        self.assertIn("is a pyramid index", res["message"])

    def test_good_handoff_goes_through(self):
        self.assertIsNone(self.run_hook(self.p.args()))

    def test_after_max_refusals_returned_still_leaves(self):
        bad = self.p.args(artifacts=[str(self.p.index)])
        for _ in range(check.MAX_REFUSALS):
            self.assertEqual(self.run_hook(bad)["action"], "block")
        self.assertEqual(self.run_hook(bad)["action"], "block")  # "done" no longer accepted
        returned = self.p.args(artifacts=[str(self.p.index)], status="returned", needs="x")
        self.assertIsNone(self.run_hook(returned))


@unittest.skipUnless(AGENT_DIR, "set HERMES_AGENT_DIR to a Hermes checkout to compare with the gateway")
class GatewayParity(Base):
    """The gate agrees with the gateway's own extraction of bare local paths from a summary."""
    spaced = False

    def setUp(self):
        super().setUp()
        if AGENT_DIR not in sys.path:
            sys.path.insert(0, AGENT_DIR)
        from gateway.platforms.base import BasePlatformAdapter  # noqa: E402
        self.extract = BasePlatformAdapter.extract_local_files

    def test_bare_path_is_uploaded_by_the_gateway_and_refused_by_the_gate(self):
        summary = f"Done. Pyramid: {self.p.index}"
        self.assertEqual(self.extract(summary)[0], [str(self.p.index)])
        self.assertEqual(check.summary_uploads(summary), [str(self.p.index)])

    def test_backticked_path_is_neither(self):
        summary = f"Done. Pyramid: `{self.p.index}`"
        self.assertEqual(self.extract(summary)[0], [])
        self.assertEqual(check.summary_uploads(summary), [])

    def test_spaced_path_is_neither(self):
        spaced = Pyramid(self.tmp / "s", spaced=True)
        summary = f"Done. Pyramid: {spaced.index}"
        self.assertEqual(self.extract(summary)[0], [])
        self.assertEqual(check.summary_uploads(summary), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
