#!/usr/bin/env python3
"""Tests for plugins/org-handoff-check: the handoff gate on `kanban_complete` (and the delivery
policy on `kanban_request_review`), with the focus on what the gateway delivers to people.

The canonical pyramid keeps its local Markdown links (a relative link inside the pyramid, an
absolute link to another profile's pyramid, both in a work directory whose path has spaces, as on
a synced drive). Those links open "Not Found" when a chat renders them, so the gate admits one
attachment, the card's own plain-text `00-brief.txt`, and holds the brief and every delivered view
of `summary`/`result` to a fail-closed link policy.

`NotifierModel` below is a copy of the Hermes gateway code that turns a completion into chat
messages and uploads (hermes-agent a6a705983d: tools/kanban_tools.py, hermes_cli/kanban_db.py,
gateway/kanban_watchers.py, gateway/kanban_watchers_notifier.py, gateway/platforms/base.py,
plugins/platforms/slack/adapter.py). `NotifierParity` runs cases through the gate and the model
and checks the invariant: whatever the gate admits, people receive no file but the brief and no
clickable link but an approved https URL; and every refused case would really have delivered
something unsafe. It runs in CI (standard library only). With HERMES_AGENT_DIR set to a Hermes
checkout (run with the Hermes Python), `LiveGatewayDrift` also checks that the model still
matches the live gateway code, and drives the live artifact delivery with a recording adapter.

    python3 scripts/test_org_handoff_check.py
    HERMES_AGENT_DIR=/path/to/hermes-agent /path/to/hermes/python3 scripts/test_org_handoff_check.py
"""
from __future__ import annotations

import asyncio
import importlib.util
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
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
Local path (on the Hermes host, not a link): {dir}/
Local path (on the Hermes host, not a link): {peer}/
"""


# --------------------------------------------------------------------------------------------------
# NotifierModel: the gateway's delivery path, copied (hermes-agent a6a705983d). LiveGatewayDrift
# fails when the live code no longer behaves like this copy.
# --------------------------------------------------------------------------------------------------
class NotifierModel:
    # gateway/platforms/base.py
    MEDIA_DELIVERY_EXTS = (
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tiff", ".svg",
        ".mp4", ".mov", ".avi", ".mkv", ".webm", ".3gp",
        ".mp3", ".m2a", ".wav", ".ogg", ".opus", ".m4a", ".flac",
        ".pdf", ".docx", ".doc", ".odt", ".rtf", ".txt", ".md", ".epub",
        ".xlsx", ".xls", ".ods", ".csv", ".tsv", ".json", ".xml", ".yaml", ".yml",
        ".kmz", ".kml", ".geojson", ".gpx",
        ".pptx", ".ppt", ".odp", ".key",
        ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".apk", ".ipa",
        ".html", ".htm")
    _FENCED_CODE_RE = re.compile(r'```[^\n]*\n.*?```', re.DOTALL)
    _INLINE_CODE_RE = re.compile(r'`[^`\n]+`')

    @classmethod
    def extract_local_files(cls, content: str) -> list:
        ext_part = '|'.join(e.lstrip('.') for e in cls.MEDIA_DELIVERY_EXTS)
        path_re = re.compile(
            r'(?<![/:\w.])(?:~/|/|[A-Za-z]:[/\\])(?:[\w.\-]+[/\\])*[\w.\-]+\.(?:' + ext_part + r')\b',
            re.IGNORECASE)
        spans = [m.span() for rx in (cls._FENCED_CODE_RE, cls._INLINE_CODE_RE) for m in rx.finditer(content)]
        unique: dict = {}
        for match in path_re.finditer(content):
            if any(s <= match.start() < e for s, e in spans):
                continue
            expanded = os.path.expanduser(match.group(0))
            if os.path.isfile(expanded):
                unique.setdefault(expanded, match.group(0))
        return list(unique)

    # hermes_cli/kanban_db.py
    @staticmethod
    def first_line(text, limit: int) -> str:
        lines = (text or "").strip().splitlines()
        return lines[0][:limit] if lines else ""

    @staticmethod
    def merge_artifacts(metadata, artifacts) -> dict:
        """tools/kanban_tools.py: _coerce_str_list(strip=True), then _merge_artifacts."""
        if isinstance(artifacts, str):
            artifacts = [artifacts]
        artifacts = [str(x).strip() for x in (artifacts or []) if str(x).strip()]
        metadata = dict(metadata or {})
        if not artifacts:
            return metadata
        existing = metadata.get("artifacts")
        if isinstance(existing, (list, tuple)):
            merged = (str(item).strip() for item in [*existing, *artifacts])
            metadata["artifacts"] = list(dict.fromkeys(s for s in merged if s))
        else:
            metadata["artifacts"] = artifacts
        return metadata

    @staticmethod
    def prose_artifacts(metadata, workspace, summary, result) -> dict:
        """_merge_completion_prose_artifacts: files under the scratch workspace named in prose."""
        if not workspace:
            return metadata
        text = "\n".join(part for part in (summary, result) if part)
        found = []
        for match in re.finditer(re.escape(str(workspace)) + r"(?:[/\\][^\s`\"'<>]+)", text):
            raw = match.group(0).rstrip(".,;:!?)]}")
            if Path(raw).is_file():
                found.append(raw)
        if not found:
            return metadata
        metadata = dict(metadata or {})
        merged = list(metadata.get("artifacts") or [])
        metadata["artifacts"] = merged + [p for p in found if p not in merged]
        return metadata

    @classmethod
    def event_payload(cls, summary, result, metadata) -> dict:
        """_completed_event_payload (request_review builds the same summary and artifacts)."""
        handoff = summary if summary is not None else result
        payload = {"summary": cls.first_line(handoff, 400) or None}
        raw = (metadata or {}).get("artifacts")
        if isinstance(raw, (list, tuple)):
            cleaned = [str(p).strip() for p in raw if isinstance(p, str) and str(p).strip()]
            if cleaned:
                payload["artifacts"] = cleaned
        return payload

    @classmethod
    def uploads(cls, payload: dict, task_result) -> list:
        """gateway/kanban_watchers.py _deliver_kanban_artifacts, before filter_local_delivery_paths
        (which only drops paths, so this is a superset)."""
        raw_paths = [p for p in payload.get("artifacts") or [] if isinstance(p, str)]
        prose = cls.extract_local_files(payload["summary"]) if payload.get("summary") else []
        if task_result:
            prose += cls.extract_local_files(str(task_result))
        staged = {os.path.basename(p) for p in raw_paths}
        raw_paths += [p for p in prose if os.path.basename(p) not in staged]
        out: list = []
        for path in raw_paths:
            expanded = os.path.expanduser(path) if path else ""
            if expanded and expanded not in out and os.path.isfile(expanded):
                out.append(expanded)
        return out

    @classmethod
    def ping(cls, payload: dict, task_result, review: bool = False) -> str:
        """gateway/kanban_watchers_notifier.py _fmt_completed / _fmt_review_requested (handoff part)."""
        summary = payload.get("summary")
        if review:
            return str(summary)[:200] if summary else ""
        if summary:
            return cls.first_line(str(summary), 200)
        if task_result:
            return cls.first_line(task_result, 160)
        return ""

    @staticmethod
    def slack_format(content: str) -> str:
        """plugins/platforms/slack/adapter.py format_message: the link-relevant passes."""
        if not content:
            return content
        placeholders: dict = {}
        counter = [0]

        def _ph(value: str) -> str:
            key = f"\x00SL{counter[0]}\x00"
            counter[0] += 1
            placeholders[key] = value
            return key

        text = re.sub(r"<!(?:everyone|channel|here)(?:\|[^>\n]*)?>", lambda m: m.group(0).replace("<", "&lt;", 1),
                      content, flags=re.IGNORECASE)

        def _convert_markdown_link(m):
            url = m.group(2).strip()
            if url.startswith("<") and url.endswith(">"):
                url = url[1:-1].strip()
            return _ph(f"<{url}|{m.group(1)}>")

        passes = (
            (r"(```(?:[^\n]*\n)?[\s\S]*?```)", lambda m: _ph(m.group(0)), 0),
            (r"(`[^`]+`)", lambda m: _ph(m.group(0)), 0),
            (r"(?<!!)\[([^\]]+)\]\(([^()]*(?:\([^()]*\)[^()]*)*)\)", _convert_markdown_link, 0),
            (r"(<(?:[@#!]|(?:https?|mailto|tel):)[^>\n]+>)", lambda m: _ph(m.group(1)), 0),
            None)
        for step in passes:
            if step is None:
                text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            else:
                pattern, fn, flags = step
                text = re.sub(pattern, fn, text, flags=flags)
        for key in reversed(placeholders):
            text = text.replace(key, placeholders[key])
        return text

    @classmethod
    def deliver(cls, args: dict, workspace: str = "", task_result=None, review: bool = False):
        """(uploaded files, Slack mrkdwn of the handoff line) for one board call."""
        meta = args.get("metadata") if isinstance(args.get("metadata"), dict) else {}
        meta = cls.merge_artifacts(meta, args.get("artifacts"))
        summary = args.get("summary")
        result = None if review else args.get("result")
        if not review:
            meta = cls.prose_artifacts(meta, workspace, summary, result)
            task_result = result if result is not None else task_result
        payload = cls.event_payload(summary, result, meta)
        return cls.uploads(payload, task_result), cls.slack_format(cls.ping(payload, task_result, review))


# The invariant, stated independently of the plugin's regexes.
_SLACK_LINK = re.compile(r"<([^>|\s]+)(?:\|[^>]*)?>")
_AUTOLINKABLE = re.compile(
    r"(?i)(?:[a-z][a-z0-9+.-]*:[^\s<>`]+|www\.[^\s<>`]+|[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b[^\s<>`]*"
    r"|\b\d{1,3}(?:\.\d{1,3}){3}\b)")


def _browser_host_ok(url: str) -> bool:
    """WHATWG-style for https: a backslash counts as a slash, userinfo ends at the last @ of the
    authority, and the host must be exactly github.com or gitlab.com with no port."""
    m = re.match(r"(?i)^https:[/\\]{2}([^/\\?#]*)", url)
    return bool(m) and m.group(1).lower() in ("github.com", "gitlab.com")


def unsafe_for_people(uploads: list, mrkdwn: str, brief: Path) -> list:
    """What breaks the invariant: a file other than the brief, or a link not to an approved host."""
    out = [f"upload {u}" for u in uploads if os.path.realpath(u) != os.path.realpath(brief)]
    for m in _SLACK_LINK.finditer(mrkdwn):
        if not _browser_host_ok(m.group(1)):
            out.append(f"link {m.group(0)}")
    plain = re.sub(r"```[\s\S]*?```|`[^`]+`", " ", _SLACK_LINK.sub(" ", mrkdwn))
    for m in _AUTOLINKABLE.finditer(plain):
        token = m.group(0).rstrip(".,;:!?)]}'\"")
        if not _browser_host_ok(token):
            out.append(f"autolink {token}")
    return out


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
        self.write_brief(GOOD_BRIEF.format(pr=PR_URL, dir=self.dir, peer=self.peer_index.parent))

    def write_brief(self, text: str) -> None:
        self.brief.write_text(text, encoding="utf-8")

    def summary(self) -> str:
        return f"{PR_URL} Done: the gate is fixed.\nPyramid: `{self.index}`"

    def args(self, artifacts=None, status="done", summary=None, **meta) -> dict:
        metadata = {"status": status, "pyramid": str(self.index), "pr_url": PR_URL, **meta}
        return {"summary": summary if summary is not None else self.summary(),
                "metadata": metadata,
                "artifacts": [str(self.brief)] if artifacts is None else artifacts}


class Base(unittest.TestCase):
    spaced = True

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="org-handoff-check-"))
        self.p = Pyramid(self.tmp, spaced=self.spaced)
        self.workspace = self.tmp / "workspace"
        self.workspace.mkdir()
        env = mock.patch.dict(os.environ, {"HERMES_KANBAN_WORKSPACE": str(self.workspace),
                                           "HERMES_KANBAN_TASK": TASK})
        env.start()
        self.addCleanup(env.stop)
        work = mock.patch.object(check, "_work_cache", self.p.work)
        work.start()
        self.addCleanup(work.stop)
        check._refusals.clear()
        check._created.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def problems(self, args: dict) -> list:
        return check.problems(args, TASK, self.p.work)

    def assertRefused(self, args: dict, *needles: str) -> str:
        found = self.problems(args)
        self.assertTrue(found, "expected a refusal")
        text = "\n".join(found)
        for needle in needles:
            self.assertIn(needle, text)
        return text

    def assertPasses(self, args: dict) -> None:
        self.assertEqual(self.problems(args), [])

    def hook(self, args: dict, tool: str = "kanban_complete"):
        return check.on_pre_tool_call(tool_name=tool, args=args)


class CanonicalPyramidStaysLocal(Base):
    def test_relative_and_absolute_local_links_stay_in_the_index_and_pass(self):
        text = self.p.index.read_text()
        self.assertIn("(<01-summary/thread-scope-result.md>)", text)
        self.assertIn(f"(<{self.p.peer_index}>)", text)
        self.assertEqual(len(check.local_links(text)), 2)
        self.assertEqual(check.broken_links(self.p.dir), [])
        self.assertPasses(self.p.args())

    def test_only_the_brief_is_uploaded(self):
        args = self.p.args()
        self.assertEqual(check._artifact_paths(args, args["metadata"]), [str(self.p.brief)])
        self.assertIn(f"Local path (on the Hermes host, not a link): {self.p.dir}/", self.p.brief.read_text())


class AttachmentsAreTheBriefOnly(Base):
    def test_the_slack_failure_index_with_relative_link_is_refused(self):
        self.assertRefused(self.p.args(artifacts=[str(self.p.index), str(self.p.brief)]),
                           "is a pyramid index", "attach 00-brief.txt instead")

    def test_index_alone_is_refused_and_brief_required(self):
        text = self.assertRefused(self.p.args(artifacts=[str(self.p.index)]), "is a pyramid index")
        self.assertIn(f"artifacts must include {self.p.brief}", text)

    def test_index_in_metadata_artifacts_is_refused(self):
        args = self.p.args()
        args["metadata"]["artifacts"] = [str(self.p.index)]
        self.assertRefused(args, "is a pyramid index")

    def test_another_pyramids_index_is_refused(self):
        self.assertRefused(self.p.args(artifacts=[str(self.p.peer_index), str(self.p.brief)]), "is a pyramid index")

    def test_every_other_file_type_is_refused(self):
        bodies = {"notes.md": "# Notes\n\n[internal][ref]\n\n[ref]: 01-summary/local.md\n",
                  "web.md": "See [the PR](https://github.com/ExampleOrg/example-repo/pull/7).\n",
                  "file.md": "[Result](file:///some/local/file.md)\n",
                  "page.html": '<a href="../01-summary/result.md">result</a>\n',
                  "remote.htm": '<a href="https://github.com/x">x</a>\n',
                  "data.csv": "a,b\n1,2\n", "report.pdf": "%PDF-1.4\n", "chart.png": "PNG\n",
                  "other.txt": "See https://evil.example/x\n"}
        for name, body in bodies.items():
            with self.subTest(name=name):
                f = self.p.dir / name
                f.write_text(body)
                self.assertRefused(self.p.args(artifacts=[str(self.p.brief), str(f)]),
                                   "is not this card's 00-brief.txt")
                args = self.p.args()
                args["metadata"]["artifacts"] = [str(f)]
                self.assertRefused(args, "is not this card's 00-brief.txt")

    def test_another_cards_brief_and_relative_paths_are_refused(self):
        peer_brief = self.p.peer_index.parent / "00-brief.txt"
        peer_brief.write_text("Result: done.\n")
        self.assertRefused(self.p.args(artifacts=[str(self.p.brief), str(peer_brief)]), "not this card's")
        self.assertRefused(self.p.args(artifacts=["00-brief.txt"]), "not this card's", "artifacts must include")

    def test_non_string_items_are_refused(self):
        self.assertRefused(self.p.args(artifacts=[str(self.p.brief), 7]), "not a path string")
        args = self.p.args()
        args["metadata"]["artifacts"] = {"a": "b"}
        self.assertRefused(args, "must be a list")

    def test_returned_needs_no_brief_and_may_attach_only_its_own(self):
        self.assertPasses(self.p.args(artifacts=[], status="returned", needs="blocked on access"))
        self.assertPasses(self.p.args(status="returned", needs="blocked on access"))
        self.assertRefused(self.p.args(artifacts=[str(self.p.index)], status="returned", needs="x"),
                           "is a pyramid index")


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

    def test_brief_too_large(self):
        self.p.write_brief("Result: done.\n" * 2000)
        self.assertRefused(self.p.args(), "keep the brief to a screen")

    def test_symlinked_brief(self):
        target = self.p.dir / "elsewhere.txt"
        target.write_text("Result: done.\n")
        self.p.brief.unlink()
        self.p.brief.symlink_to(target)
        self.assertRefused(self.p.args(), "is a symlink")

    def brief_refused(self, line: str, *needles: str) -> None:
        self.p.write_brief("Result: done.\n" + line + "\n")
        self.assertRefused(self.p.args(), *needles)

    def test_link_syntax(self):
        for line in (RELATIVE_LINE, f"- [Peer](<{self.p.peer_index}>)", "- [Peer](/tmp/peer/00-index)",
                     "[internal][ref]", "[ref]: 01-summary/local", f"<{PR_URL}|the PR>", "<https://github.com/x>",
                     '<a href="../01-summary/result">result</a>', "![chart](chart)"):
            with self.subTest(line=line):
                self.brief_refused(line, "link syntax")

    def test_local_and_other_schemes(self):
        for line in ("file:///tmp/x", "Local path (on the Hermes host, not a link): file:///tmp/x",
                     "mailto:someone", "slack://open", "javascript:alert(1)", "obsidian://open?vault=x",
                     "vscode://file/tmp/x", "C:\\Data\\x"):
            with self.subTest(line=line):
                self.brief_refused(line, "the only links people may get")

    def test_unlabelled_local_paths(self):
        for line in (f"Index: {self.p.dir}/", "See ~/notes/x", "See ./01-summary/", "See ../peer/"):
            with self.subTest(line=line):
                self.brief_refused(line, "local paths a reader may take for links")

    def test_domain_like_words_even_on_a_labelled_line(self):
        for line in (f"Local path (on the Hermes host, not a link): {self.p.index}", "See 00-index.md",
                     "Read artifacts.md", "Mail someone@example.org", "notes.example/x", "Host 10.0.0.5",
                     "www.example.org"):
            with self.subTest(line=line):
                self.brief_refused(line, "words a chat may turn into a link")

    def test_unapproved_and_ambiguous_urls(self):
        for url in ("https://files.example-drive.test/d/abc/view", "http://github.com/ExampleOrg/x",
                    "http://localhost:8080/x", "https://127.0.0.1/x", "https://github.com.evil.example/x",
                    "https://user@github.com/x", "https://github.com@evil.example/x",
                    "https://evil.example\\@github.com/path", "https://github.com\\@evil.example/x",
                    "https:\\\\evil.example/x", "https:/evil.example/x", "https:evil.example",
                    "https://github.com:abc/path", "https://github.com:443/x", "https://github.com./x",
                    "https://xn--gthub-cta.com/x", "ftp://github.com/x", "https://github.com/x|https://evil.example",
                    "https://github.com/a://b"):
            with self.subTest(url=url):
                self.brief_refused(f"Link: {url}", "the only links people may get")

    def test_approved_urls(self):
        for url in (PR_URL, PR_URL + "/", "https://github.com/ExampleOrg/example-repo/compare/main...b",
                    "https://gitlab.com/group/project/-/merge_requests/3", "HTTPS://GITHUB.COM/ExampleOrg/x",
                    "https://github.com/ExampleOrg/example-repo/pull/7#pullrequestreview-1"):
            with self.subTest(url=url):
                self.p.write_brief(f"Result: done.\nLink: {url}.\n")
                self.assertPasses(self.p.args())

    def test_no_pr_url_exception_from_metadata(self):
        for own in ("https://git.example.com/group/project/-/merge_requests/3",
                    "https://files.example-drive.test/d/abc/view", "https://localhost/x"):
            with self.subTest(pr_url=own):
                self.p.write_brief(f"Merge request: {own}\n")
                self.assertRefused(self.p.args(pr_url=own), "the only links people may get")

    def test_control_and_bidi_characters(self):
        for ch in ("\u202e", "\u200b", "\x1b", "\u2066"):
            with self.subTest(ch=repr(ch)):
                self.brief_refused(f"Result{ch}: done", "control or invisible")

    def test_plain_prose_passes_and_file_names_do_not(self):
        self.p.write_brief("Result: and/or 1/2 done, version 1.3.0, e.g. the gate; see the tests in the PR.\n")
        self.assertPasses(self.p.args())
        self.brief_refused("see scripts/test_org_handoff_check.py in the PR", "words a chat may turn into a link")


class SummaryAndResult(Base):
    """What the chat message shows, and what the gateway extracts from it for upload."""

    def test_good_summary_passes(self):
        self.assertPasses(self.p.args())
        self.assertPasses(self.p.args(summary=f"Done: plain words. Pyramid: `{self.p.index}`"))

    def test_the_original_failure_shape_in_the_summary(self):
        self.assertRefused(self.p.args(summary=f"Done. [Result and decisions](<01-summary/result.md>)\n"
                                               f"Pyramid: `{self.p.index}`"), "link syntax")

    def test_link_forms_in_summary_or_result(self):
        for text in ("[r](01-summary/result.md)", "[r][ref]", "[ref]: 01-summary/x", "<file:///tmp/x>",
                     "<https://github.com/x|ok>", "<!here>", '<a href="/x">x</a>', "[Result](file:///x/y)",
                     "mailto:a", "file:///tmp/x", "https://evil.example/x", "https://evil.example\\@github.com/p",
                     "see notes.md", "host 10.0.0.5", "see /tmp/x", "see ~/x", "a``b", "odd ` tick",
                     "`https://evil.example/x`"):
            for field in ("summary", "result"):
                with self.subTest(field=field, text=text):
                    args = self.p.args()
                    if field == "summary":
                        args["summary"] = f"Done {text}\nPyramid: `{self.p.index}`"
                    else:
                        args["result"] = f"Done {text}"
                    self.assertTrue(self.problems(args), f"{field}: {text!r} should be refused")

    def test_bare_pyramid_path_is_refused_backticked_passes(self):
        self.assertRefused(self.p.args(summary=f"Done. Pyramid: {self.p.index}"), "local paths")
        self.assertPasses(self.p.args(summary=f"Done.\nPyramid: `{self.p.index}`"))

    def test_bare_paths_of_any_deliverable_type(self):
        for name in ("report.pdf", "page.html", "data.csv", "chart.png"):
            with self.subTest(name=name):
                f = self.p.dir / name
                f.write_text("x")
                self.assertRefused(self.p.args(summary=f"Done. See {f}"), "local paths")
                self.assertPasses(self.p.args(summary=f"Done. See `{f}`"))

    def test_scratch_workspace_is_never_named(self):
        f = self.workspace / "out.md"
        f.write_text("[x](y)")
        self.assertRefused(self.p.args(summary=f"Done. Notes `{f}`"), "scratch workspace")
        args = self.p.args()
        args["result"] = f"`{f}`"
        self.assertRefused(args, "scratch workspace")

    def test_a_cut_that_splits_a_url_or_code_span(self):
        pad = "Plain words " * 16   # 192 characters: the chat cut (200) lands in what follows
        self.assertRefused(self.p.args(summary=pad + PR_URL), "cuts the URL")
        self.assertPasses(self.p.args(summary=pad + "\n" + PR_URL))
        short = "Plain words " * 15   # 180 characters: the code span opens before the cut
        self.assertRefused(self.p.args(summary=short + f"Pyramid: `{self.p.index}`"), "backticks that do not pair")
        self.assertPasses(self.p.args(summary=short + f"\nPyramid: `{self.p.index}`"))


class RequestReview(Base):
    def test_review_uploads_and_text_follow_the_same_policy(self):
        self.assertIsNone(self.hook({"summary": "Ready for review."}, "kanban_request_review"))
        self.assertIsNone(self.hook({"summary": f"Ready: {PR_URL}", "artifacts": [str(self.p.brief)]},
                                    "kanban_request_review"))
        for args in ({"summary": "Ready.", "artifacts": [str(self.p.index)]},
                     {"summary": "Ready.", "metadata": {"artifacts": [str(self.p.index)]}},
                     {"summary": "Ready: [r](<01-summary/result.md>)"}):
            with self.subTest(args=args):
                self.assertEqual(self.hook(args, "kanban_request_review")["action"], "block")


class HookEndToEnd(Base):
    def test_index_attachment_blocks_the_call(self):
        res = self.hook(self.p.args(artifacts=[str(self.p.index)]))
        self.assertEqual(res["action"], "block")
        self.assertIn("is a pyramid index", res["message"])

    def test_good_handoff_goes_through(self):
        self.assertIsNone(self.hook(self.p.args()))

    def exhaust(self):
        bad = self.p.args(artifacts=[str(self.p.index)])
        for _ in range(check.MAX_REFUSALS):
            self.assertEqual(self.hook(bad)["action"], "block")
        self.assertIn("no longer accepted", self.hook(bad)["message"])

    def test_after_max_refusals_returned_still_cannot_deliver_unsafe_things(self):
        self.exhaust()
        for args in (self.p.args(artifacts=[str(self.p.index)], status="returned", needs="x"),
                     {"summary": "Returned.", "metadata": {"status": "returned", "needs": "x",
                                                           "artifacts": [str(self.p.index)]}},
                     {"summary": "Returned: [r](<01-summary/result.md>)", "metadata": {"status": "returned"}},
                     {"summary": "Returned.", "result": f"see {self.p.index}", "metadata": {"status": "returned"}}):
            with self.subTest(args=args):
                res = self.hook(args)
                self.assertEqual(res["action"], "block")
                self.assertIn("no artifacts", res["message"])

    def test_after_max_refusals_a_plain_returned_always_leaves(self):
        self.exhaust()
        self.assertIsNone(self.hook({"summary": "Returned: the handoff check kept failing.",
                                     "metadata": {"status": "returned", "needs": "see the refusals"}}))
        self.p.index.unlink()   # even with a broken pyramid and no brief
        self.assertIsNone(self.hook({"summary": "Returned.", "metadata": {"status": "returned",
                                                                         "pyramid": str(self.p.index)}}))

    def test_kanban_block_reason_is_not_text_checked(self):
        self.assertIsNone(self.hook({"reason": "waiting on t_x"}, tool="kanban_block"))


# --------------------------------------------------------------------------------------------------
# Parity: every case through the gate and the notifier model.
# --------------------------------------------------------------------------------------------------
class NotifierParity(Base):
    spaced = False   # a work directory without spaces: the gateway's bare-path extractor sees it

    def cases(self):
        p = self.p
        (p.dir / "report.pdf").write_text("%PDF")
        (p.dir / "page.html").write_text('<a href="../01-summary/x.md">x</a>')
        ws_file = self.workspace / "notes.md"
        ws_file.write_text("[x](y)")
        good = [
            p.args(),
            p.args(summary=f"{PR_URL} Done: plain words.\nPyramid: `{p.index}`"),
            p.args(summary=f"Done. Pyramid: `{p.index}`"),
            p.args(summary="Plain words " * 16 + "\n" + PR_URL),
            p.args(artifacts=[], status="returned", needs="x", summary="Returned: no access."),
            {**p.args(), "result": "done"},
        ]
        bad = [
            p.args(artifacts=[str(p.index), str(p.brief)]),
            {**p.args(), "metadata": {**p.args()["metadata"], "artifacts": [str(p.index)]}},
            p.args(artifacts=[str(p.brief), str(p.dir / "report.pdf")]),
            p.args(artifacts=[str(p.brief), str(p.dir / "page.html")]),
            p.args(summary=f"Done. [Result and decisions](<01-summary/result.md>) Pyramid: `{p.index}`"),
            p.args(summary=f"Done. Pyramid: {p.index}"),
            p.args(summary=f"Done. See {p.dir / 'report.pdf'}"),
            p.args(summary="Done. [Result](file:///some/local/file.md)"),
            p.args(summary="Done. https://evil.example\\@github.com/path"),
            p.args(summary="Done. See notes.md"),
            p.args(summary=f"Done. Notes `{ws_file}`"),
            p.args(summary="Plain words " * 16 + PR_URL),
            {**p.args(), "result": f"see {p.dir / 'report.pdf'}"},
            {**p.args(summary=""), "result": "Done: [r](<01-summary/result.md>)"},
        ]
        return good, bad

    def test_admitted_handoffs_deliver_only_the_brief_and_approved_links(self):
        good, _ = self.cases()
        for args in good:
            with self.subTest(summary=args.get("summary")):
                self.assertEqual(self.problems(args), [])
                uploads, mrkdwn = NotifierModel.deliver(args, str(self.workspace))
                self.assertEqual(unsafe_for_people(uploads, mrkdwn, self.p.brief), [])

    def test_refused_handoffs_would_have_delivered_something_unsafe(self):
        _, bad = self.cases()
        for args in bad:
            with self.subTest(summary=args.get("summary"), artifacts=args.get("artifacts")):
                self.assertTrue(self.problems(args), "the gate must refuse this")
                uploads, mrkdwn = NotifierModel.deliver(args, str(self.workspace))
                self.assertTrue(unsafe_for_people(uploads, mrkdwn, self.p.brief),
                                "the model shows nothing unsafe: the case does not exercise the gate")

    def test_the_original_failure_renders_as_a_broken_slack_link(self):
        mrkdwn = NotifierModel.slack_format("Done. [Result and decisions](<01-summary/result.md>)")
        self.assertIn("<01-summary/result.md|Result and decisions>", mrkdwn)

    def test_review_payload_parity(self):
        args = {"summary": f"Ready: {PR_URL}", "artifacts": [str(self.p.brief)]}
        self.assertEqual(check.delivery_problems(args, {}, TASK, self.p.work, None, review=True), [])
        uploads, mrkdwn = NotifierModel.deliver(args, review=True)
        self.assertEqual(unsafe_for_people(uploads, mrkdwn, self.p.brief), [])


# --------------------------------------------------------------------------------------------------
# Live drift: the model still matches the gateway (needs a Hermes checkout and its Python).
# --------------------------------------------------------------------------------------------------
@unittest.skipUnless(AGENT_DIR, "set HERMES_AGENT_DIR to a Hermes checkout to compare with the gateway")
class LiveGatewayDrift(NotifierParity):
    def setUp(self):
        super().setUp()
        if AGENT_DIR not in sys.path:
            sys.path.insert(0, AGENT_DIR)
        from gateway.platforms import base  # noqa: E402
        from hermes_cli import kanban_db  # noqa: E402
        self.base, self.kdb = base, kanban_db

    def all_args(self):
        good, bad = self.cases()
        return good + bad

    def texts(self):
        out = []
        for args in self.all_args():
            out += [args.get("summary") or "", args.get("result") or ""]
        return [t for t in dict.fromkeys(out) if t]

    def test_extension_list_matches(self):
        self.assertEqual(tuple(self.base.MEDIA_DELIVERY_EXTS), NotifierModel.MEDIA_DELIVERY_EXTS)

    def test_extract_local_files_matches(self):
        for text in self.texts():
            with self.subTest(text=text):
                self.assertEqual(self.base.BasePlatformAdapter.extract_local_files(text)[0],
                                 NotifierModel.extract_local_files(text))

    def test_event_payload_matches(self):
        for args in self.all_args():
            with self.subTest(summary=args.get("summary")):
                meta = NotifierModel.merge_artifacts(args.get("metadata"), args.get("artifacts"))
                summary, result = args.get("summary"), args.get("result")
                live = self.kdb._completed_event_payload(result, summary if summary is not None else result, [], meta)
                model = NotifierModel.event_payload(summary, result, meta)
                self.assertEqual(live.get("summary"), model.get("summary"))
                self.assertEqual(live.get("artifacts"), model.get("artifacts"))

    def test_slack_format_matches_on_links(self):
        try:
            from plugins.platforms.slack.adapter import SlackAdapter  # noqa: E402
        except Exception as exc:  # the Slack SDK is not installed in this Python
            self.skipTest(f"Slack adapter not importable: {exc}")
        for text in self.texts() + ["Done. [Result and decisions](<01-summary/result.md>)"]:
            with self.subTest(text=text):
                live = SlackAdapter.format_message(SimpleNamespace(), text)
                self.assertEqual(sorted(_SLACK_LINK.findall(live)),
                                 sorted(_SLACK_LINK.findall(NotifierModel.slack_format(text))))

    def deliver_live(self, args: dict) -> list:
        from gateway.kanban_watchers import GatewayKanbanWatchersMixin  # noqa: E402
        meta = NotifierModel.merge_artifacts(args.get("metadata"), args.get("artifacts"))
        meta = NotifierModel.prose_artifacts(meta, str(self.workspace), args.get("summary"), args.get("result"))
        summary, result = args.get("summary"), args.get("result")
        payload = self.kdb._completed_event_payload(result, summary if summary is not None else result, [], meta)
        sent: list = []
        base = self.base

        class Adapter:
            extract_local_files = staticmethod(base.BasePlatformAdapter.extract_local_files)

            async def send_document(self, chat_id, file_path, metadata=None):
                sent.append(file_path)

            async def send_multiple_images(self, chat_id, images, metadata=None):
                sent.extend(i[0] for i in images)

            async def send_video(self, chat_id, video_path, metadata=None):
                sent.append(video_path)

        asyncio.run(GatewayKanbanWatchersMixin._deliver_kanban_artifacts(
            SimpleNamespace(), adapter=Adapter(), chat_id="c", metadata={}, event_payload=payload,
            task=SimpleNamespace(result=result)))
        return [str(s) for s in sent]

    def test_live_artifact_delivery(self):
        good, bad = self.cases()
        for args in good:
            with self.subTest(good=args.get("summary")):
                sent = self.deliver_live(args)
                self.assertTrue(set(map(os.path.realpath, sent)) <= {os.path.realpath(self.p.brief)}, sent)
        # The live gateway really does upload what the gate refuses (first four bad cases: attachments).
        for args in bad[:4]:
            with self.subTest(bad=args.get("artifacts")):
                sent = self.deliver_live(args)
                self.assertTrue([s for s in sent if os.path.realpath(s) != os.path.realpath(self.p.brief)], sent)


if __name__ == "__main__":
    unittest.main(verbosity=2)
